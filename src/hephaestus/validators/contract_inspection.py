import ast
from pathlib import Path

from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.architecture.class_index import ClassIndex
from hephaestus.data_classes.architecture.contract import Contract
from hephaestus.exceptions.engineering_error import EngineeringError


class ContractInspection:
    def classes(self, root: Path, name: str) -> ClassIndex:
        path = root / Policy.safe_path(name)
        if not path.is_file():
            return ClassIndex(())
        tree = ast.parse(path.read_text())
        found = tuple(node for node in tree.body if isinstance(node, ast.ClassDef))
        if (sum(isinstance(node, ast.ClassDef) for node in ast.walk(tree)) != len(found)
                or len({node.name for node in found}) != len(found)):
            raise EngineeringError("Nested or duplicate classes require architectural approval: " + name)
        return ClassIndex(found)

    def _base_name(self, node: ast.expr) -> str:
        if isinstance(node, ast.Subscript):
            return self._base_name(node.value)
        if isinstance(node, ast.Name):
            return node.id
        return node.attr if isinstance(node, ast.Attribute) else ""

    def protocol(self, node: ast.ClassDef) -> bool:
        return any(self._base_name(base) == "Protocol" for base in node.bases)

    def _methods(self, node: ast.ClassDef) -> frozenset[str]:
        return frozenset(item.name for item in node.body
                         if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
                         and not item.name.startswith("_"))

    def check(self, root: Path, contract: Contract) -> None:
        impl = self.classes(root, contract.implementation_file).get(contract.implementation)
        iface = self.classes(root, contract.protocol_file).get(contract.protocol)
        consumer = self.classes(root, contract.consumer_file).get(contract.consumer)
        if (impl is None or iface is None or consumer is None or not self.protocol(iface)
                or self.protocol(impl) or impl is iface or impl.bases
                or not self._methods(iface) or not self._methods(iface) <= self._methods(impl)):
            raise EngineeringError("Unfulfilled Protocol: " + contract.protocol)
        if any(isinstance(node, ast.Call) and self._base_name(node.func) == contract.implementation
               for node in ast.walk(consumer)):
            raise EngineeringError("Consumer directly constructs concrete implementation: "
                                   + contract.consumer)
        constructors = [node for node in consumer.body if isinstance(node, ast.FunctionDef)
                        and node.name == "__init__"]
        if not any(self._injected((consumer, node), (contract.protocol, self._methods(iface)))
                   for node in constructors):
            raise EngineeringError("Consumer does not use injected Protocol: " + contract.consumer)

    def _injected(self, nodes: tuple[ast.ClassDef, ast.FunctionDef],
                  specification: tuple[str, frozenset[str]]) -> bool:
        consumer, constructor = nodes
        name, methods = specification
        arguments = {arg.arg for arg in (*constructor.args.posonlyargs, *constructor.args.args,
                                       *constructor.args.kwonlyargs)
                     if arg.annotation is not None and self._base_name(arg.annotation) == name}
        stored: set[str] = set()
        for item in ast.walk(constructor):
            targets: list[ast.expr]
            value: ast.expr | None
            if isinstance(item, ast.Assign):
                targets, value = item.targets, item.value
            elif isinstance(item, ast.AnnAssign):
                targets, value = [item.target], item.value
            else:
                continue
            if not isinstance(value, ast.Name) or value.id not in arguments:
                continue
            stored.update(target.attr for target in targets if isinstance(target, ast.Attribute)
                          and isinstance(target.value, ast.Name) and target.value.id == "self")
        calls = {ast.unparse(item.func) for method in consumer.body
                 if isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef))
                 and method.name != "__init__" for item in ast.walk(method)
                 if isinstance(item, ast.Call)}
        return any(f"self.{field}.{method}" in calls for field in stored for method in methods)
