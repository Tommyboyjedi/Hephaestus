import ast
from pathlib import Path

from .domain import Contract, EngineeringError
from .policy import safe_path


def classes(root: Path, name: str) -> dict[str, ast.ClassDef]:
    path = root / name
    if not path.is_file():
        return {}
    tree = ast.parse(path.read_text())
    found = {node.name: node for node in tree.body if isinstance(node, ast.ClassDef)}
    if sum(isinstance(node, ast.ClassDef) for node in ast.walk(tree)) != len(found):
        raise EngineeringError("Nested or duplicate classes require architectural approval: " + name)
    return found


def base_name(node: ast.expr) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Subscript):
        return base_name(node.value)
    return ""


def protocol(node: ast.ClassDef) -> bool:
    return any(base_name(base) == "Protocol" for base in node.bases)


def methods(node: ast.ClassDef) -> set[str]:
    return {item.name for item in node.body if isinstance(item, (ast.FunctionDef,
            ast.AsyncFunctionDef)) and not item.name.startswith("_")}


def parse_contracts(raw: object) -> tuple[Contract, ...]:
    if not isinstance(raw, list):
        raise EngineeringError("Architect must supply a contracts array")
    result: list[Contract] = []
    for item in raw:
        if (not isinstance(item, dict) or set(item) != set(Contract.__dataclass_fields__)
                or not all(isinstance(value, str) and value for value in item.values())):
            raise EngineeringError("Invalid architectural contract")
        for key in ("implementation_file", "protocol_file", "consumer_file"):
            safe_path(item[key])
        contract = Contract(**item)
        if any((old.implementation_file, old.implementation) == (
                contract.implementation_file, contract.implementation) for old in result):
            raise EngineeringError("Duplicate implementation contract")
        result.append(contract)
    return tuple(result)


class Standards:
    def check(self, roots: tuple[Path, Path], specification: tuple[
            tuple[str, ...], tuple[Contract, ...], tuple[str, ...]]) -> None:
        baseline, candidate = roots
        changed, contracts, exceptions = specification
        indexed = {(c.implementation_file, c.implementation): c for c in contracts}
        for contract in contracts:
            self._contract(candidate, contract)
        for name in changed:
            if not name.endswith(".py"):
                continue
            existing = classes(baseline, name)
            current = classes(candidate, name)
            for class_name, previous in existing.items():
                if protocol(previous) and (class_name not in current or
                        ast.dump(previous) != ast.dump(current[class_name])):
                    raise EngineeringError("Existing Protocol changed: " + class_name)
            for class_name, node in current.items():
                start = min([node.lineno, *(item.lineno for item in node.decorator_list)])
                if node.end_lineno is None or node.end_lineno - start + 1 > 100:
                    raise EngineeringError("Class exceeds 100 lines: " + name + ":" + class_name)
                old = existing.get(class_name)
                if old is not None and ast.dump(old) == ast.dump(node):
                    continue
                if name + ":" + class_name in exceptions:
                    continue
                check_methods(node)
                if not protocol(node) and (name, class_name) not in indexed:
                    kind = "new" if class_name not in existing else "modified"
                    raise EngineeringError("Missing " + kind + " behavioural contract: " + class_name)

    def _contract(self, root: Path, contract: Contract) -> None:
        impl = classes(root, contract.implementation_file).get(contract.implementation)
        iface = classes(root, contract.protocol_file).get(contract.protocol)
        consumer = classes(root, contract.consumer_file).get(contract.consumer)
        if (impl is None or iface is None or consumer is None or not protocol(iface)
                or protocol(impl) or impl is iface or impl.bases
                or not methods(iface) or not methods(iface) <= methods(impl)):
            raise EngineeringError("Unfulfilled Protocol: " + contract.protocol)
        if any(isinstance(node, ast.Call) and base_name(node.func) == contract.implementation
               for node in ast.walk(consumer)):
            raise EngineeringError("Consumer directly constructs concrete implementation: "
                                   + contract.consumer)
        constructors = [node for node in consumer.body if isinstance(node, ast.FunctionDef)
                        and node.name == "__init__"]
        if not any(injected_and_used(consumer, node, (contract.protocol, methods(iface)))
                   for node in constructors):
            raise EngineeringError("Consumer does not use injected Protocol: " + contract.consumer)


def injected_and_used(consumer: ast.ClassDef, constructor: ast.FunctionDef,
                      specification: tuple[str, set[str]]) -> bool:
    """Check that the annotated constructor dependency is actually stored and used."""
    name, interface_methods = specification
    arguments = {arg.arg for arg in (*constructor.args.posonlyargs, *constructor.args.args,
                                   *constructor.args.kwonlyargs)
                 if arg.annotation is not None and base_name(arg.annotation) == name}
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
    return any(f"self.{field}.{method}" in calls for field in stored
               for method in interface_methods)


def check_methods(node: ast.ClassDef) -> None:
    for method in node.body:
        if not isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        args = method.args
        positional = [*args.posonlyargs, *args.args]
        if positional and positional[0].arg in ("self", "cls"):
            positional = positional[1:]
        substantive = [*positional, *args.kwonlyargs]
        if len(substantive) > 2 or args.vararg or args.kwarg:
            raise EngineeringError("Too many substantive parameters: " + node.name + "." + method.name)
        if method.returns is None or any(arg.annotation is None for arg in substantive):
            raise EngineeringError("Missing type annotation: " + node.name + "." + method.name)
