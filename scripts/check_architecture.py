"""Deterministic self-compliance checks. AST tooling is kept outside production services."""

import ast
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def name_of(node: ast.expr) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return ""


def methods(node: ast.ClassDef) -> dict[str, ast.FunctionDef | ast.AsyncFunctionDef]:
    return {item.name: item for item in node.body
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))}


def is_port(node: ast.ClassDef) -> bool:
    return any(name_of(base) == "Protocol" for base in node.bases)


def is_property(node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    return any(name_of(item) == "property" for item in node.decorator_list)


def annotation_names(tree: ast.AST) -> set[str]:
    expressions = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.arg, ast.AnnAssign)) and node.annotation is not None:
            expressions.append(node.annotation)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.returns is not None:
            expressions.append(node.returns)
    return {item.id for expression in expressions for item in ast.walk(expression)
            if isinstance(item, ast.Name)}


def annotation_site(site: str, modules: dict[str, ast.Module]) -> str:
    """Resolve the declared parameter/local/field at its named lexical boundary."""
    parts = site.split(".")
    scope: ast.AST | None = modules.get(parts[0])
    for part in parts[1:-1]:
        if not isinstance(scope, (ast.Module, ast.ClassDef)):
            return ""
        scope = next((node for node in scope.body
                      if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
                      and node.name == part), None)
    if scope is None:
        return ""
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



def class_rules(key: str, node: ast.ClassDef) -> list[str]:
    errors: list[str] = []
    start = min([node.lineno, *(item.lineno for item in node.decorator_list)])
    if node.end_lineno is None or node.end_lineno - start + 1 > 100:
        errors.append(key + ": class exceeds 100 physical lines")
    for method in methods(node).values():
        args = method.args
        positional = [*args.posonlyargs, *args.args]
        if positional and positional[0].arg in ("self", "cls"):
            positional = positional[1:]
        substantive = [*positional, *args.kwonlyargs]
        if len(substantive) > 2 or args.vararg or args.kwarg:
            errors.append(key + "." + method.name + ": more than two substantive parameters")
        if method.returns is None or any(arg.annotation is None for arg in substantive):
            errors.append(key + "." + method.name + ": missing type annotation")
    return errors


def contract_rules(binding: dict[str, Any], context: tuple[
        dict[str, ast.ClassDef], dict[str, ast.Module]]) -> list[str]:
    classes, modules = context
    implementation, port = binding["implementation"], binding["port"]
    if implementation not in classes or port not in classes:
        return ["Stale or unknown contract: " + implementation + " -> " + port]
    impl, interface = classes[implementation], classes[port]
    if not is_port(interface) or is_port(impl):
        return ["Invalid implementation/Protocol pair: " + implementation]
    if impl.bases:
        return [implementation + ": use structural composition, not concrete inheritance"]
    interface_methods = {name for name, method in methods(interface).items()
                         if not is_property(method)}
    if not interface_methods or not interface_methods <= methods(impl).keys():
        return [implementation + ": missing Protocol methods"]
    # Structural signatures and read-only property compatibility are verified by strict mypy.
    errors = []
    annotation = modules[binding["annotation_module"]]
    if interface.name not in annotation_names(annotation):
        errors.append(implementation + ": no consuming Protocol annotation")
    sites = binding.get("annotation_sites", [])
    if not sites or any(annotation_site(site, modules) != interface.name for site in sites):
        errors.append(implementation + ": registered consumer boundary lacks exact Protocol type")
    receiver = binding["receiver"]
    calls = {ast.unparse(node.func) for node in ast.walk(modules[binding["consumer_module"]])
             if isinstance(node, ast.Call)}
    for method in interface_methods:
        if receiver + "." + method not in calls:
            errors.append(implementation + ": unused contract method " + method)
    return errors


def dependency_rules(modules: dict[str, ast.Module], concrete: set[str]) -> list[str]:
    errors = []
    for name, tree in modules.items():
        if name == "composition":
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    if alias.name in concrete or alias.name == "*":
                        errors.append(name + ": concrete service import outside composition")
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load) and node.id in concrete:
                errors.append(name + ": concrete dependency " + node.id)
            if isinstance(node, ast.Attribute) and node.attr in concrete:
                errors.append(name + ": qualified concrete dependency " + node.attr)
    return errors


def permitted_exception(node: ast.ClassDef) -> bool:
    if any(name_of(base) in ("StrEnum", "Enum", "RuntimeError") for base in node.bases):
        return True
    return any(isinstance(decorator, ast.Call) and name_of(decorator.func) == "dataclass"
               and any(keyword.arg == "frozen" and isinstance(keyword.value, ast.Constant)
                       and keyword.value.value is True for keyword in decorator.keywords)
               for decorator in node.decorator_list)


def audit(root: Path) -> list[str]:
    config: dict[str, Any] = json.loads((root / "architecture.json").read_text())
    modules = {".".join(path.relative_to(root / "src/hephaestus").with_suffix("").parts):
               ast.parse(path.read_text())
               for path in sorted((root / "src/hephaestus").rglob("*.py"))}
    classes = {module + "." + node.name: node for module, tree in modules.items()
               for node in tree.body if isinstance(node, ast.ClassDef)}
    errors = []
    if not classes:
        return ["No production classes found"]
    for module, tree in modules.items():
        if sum(isinstance(node, ast.ClassDef) for node in ast.walk(tree)) != sum(
                isinstance(node, ast.ClassDef) for node in tree.body):
            errors.append(module + ": nested classes are not allowed")
    binding_names = [item["implementation"] for item in config["bindings"]]
    exception_names = [item["name"] for item in config["exceptions"]]
    ports = {item["port"] for item in config["bindings"]}
    if (len(set(binding_names + exception_names)) != len(binding_names + exception_names)
            or ports & (set(binding_names) | set(exception_names))):
        errors.append("Duplicate or overlapping architecture registry entry")
    registered = set(binding_names) | set(exception_names) | ports
    errors.extend("Unregistered class: " + key for key in sorted(classes.keys() - registered))
    errors.extend("Stale registry entry: " + key for key in sorted(registered - classes.keys()))
    for key, node in classes.items():
        errors.extend(class_rules(key, node))
    for item in config["exceptions"]:
        key = item["name"]
        if key in classes and (not item["reason"].strip() or
                set(methods(classes[key])) != set(item["methods"])
                or not permitted_exception(classes[key])):
            errors.append(key + ": exception is stale or now contains additional behaviour")
    for binding in config["bindings"]:
        errors.extend(contract_rules(binding, (classes, modules)))
    errors.extend(dependency_rules(modules, {key.split(".")[-1] for key in binding_names}))
    return errors


def main() -> int:
    errors = audit(ROOT)
    if errors:
        print("\n".join(errors))
        return 1
    print("Hephaestus architecture: all registered structural gates passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
