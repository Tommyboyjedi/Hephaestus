import ast

from hephaestus.data_classes.architecture.binding import Binding
from hephaestus.data_classes.architecture.source_index import SourceIndex
from hephaestus.data_classes.architecture.value_exception import ValueException


class BindingAudit:
    def check(self, binding: Binding, source: SourceIndex) -> tuple[str, ...]:
        impl = source.class_node(binding.implementation)
        interface = source.class_node(binding.port)
        consumer = source.module(binding.consumer_module)
        if impl is None or interface is None or consumer is None:
            return ("Stale or unknown contract: " + binding.implementation,)
        if not self._protocol(interface) or self._protocol(impl) or impl.bases:
            return (binding.implementation + ": use structural composition, not concrete inheritance",)
        required = {node.name for node in self._methods(interface)
                    if not any(self._name(decorator) == "property"
                               for decorator in node.decorator_list)}
        if not required or not required <= {node.name for node in self._methods(impl)}:
            return (binding.implementation + ": missing Protocol methods",)
        errors = []
        if not binding.annotation_sites or any(
                self._annotation(site, source) != interface.name for site in binding.annotation_sites):
            errors.append(binding.implementation + ": registered consumer boundary lacks exact Protocol type")
        calls = {ast.unparse(node.func) for node in ast.walk(consumer) if isinstance(node, ast.Call)}
        used = {method for method in required if binding.receiver + "." + method in calls}
        for site in binding.additional_consumers:
            tree = source.module(site.module)
            if tree is None:
                continue
            extra = {ast.unparse(node.func) for node in ast.walk(tree) if isinstance(node, ast.Call)}
            used.update(method for method in required if site.receiver + "." + method in extra)
        for method in required:
            if method not in used:
                errors.append(binding.implementation + ": unused contract method " + method)
        return tuple(errors)

    def exception_valid(self, entry: ValueException, source: SourceIndex) -> bool:
        node = source.class_node(entry.name)
        if node is None or not entry.reason.strip():
            return False
        if {method.name for method in self._methods(node)} != set(entry.methods):
            return False
        if any(self._name(base) in ("StrEnum", "Enum", "RuntimeError") for base in node.bases):
            return True
        return any(isinstance(decorator, ast.Call) and self._name(decorator.func) == "dataclass"
                   and any(keyword.arg == "frozen" and isinstance(keyword.value, ast.Constant)
                           and keyword.value.value is True for keyword in decorator.keywords)
                   for decorator in node.decorator_list)

    def _name(self, node: ast.expr) -> str:
        if isinstance(node, ast.Name):
            return node.id
        return node.attr if isinstance(node, ast.Attribute) else ""

    def _protocol(self, node: ast.ClassDef) -> bool:
        return any(self._name(base) == "Protocol" for base in node.bases)

    def _methods(self, node: ast.ClassDef) -> tuple[ast.FunctionDef | ast.AsyncFunctionDef, ...]:
        return tuple(item for item in node.body
                     if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)))

    def _annotation(self, site: str, source: SourceIndex) -> str:
        parts = site.split(".")
        split = next((index for index in range(len(parts) - 1, 0, -1)
                      if source.module(".".join(parts[:index])) is not None), 0)
        scope: ast.AST | None = source.module(".".join(parts[:split]))
        for part in parts[split:-1]:
            if not isinstance(scope, (ast.Module, ast.ClassDef)):
                return ""
            scope = next((node for node in scope.body
                          if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
                          and node.name == part), None)
        name = parts[-1]
        if isinstance(scope, (ast.FunctionDef, ast.AsyncFunctionDef)):
            arguments = (*scope.args.posonlyargs, *scope.args.args, *scope.args.kwonlyargs)
            for arg in arguments:
                if arg.arg == name and arg.annotation is not None:
                    return ast.unparse(arg.annotation)
        if isinstance(scope, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            for item in scope.body:
                if (isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name)
                        and item.target.id == name):
                    return ast.unparse(item.annotation)
        return ""
