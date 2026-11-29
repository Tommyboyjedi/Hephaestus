import ast
from pathlib import Path

from .domain import Contract, EngineeringError


def classes(root: Path, name: str) -> dict[str, ast.ClassDef]:
    path = root / name
    if not path.is_file():
        return {}
    return {node.name: node for node in ast.parse(path.read_text()).body
            if isinstance(node, ast.ClassDef)}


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
    result = []
    for item in raw:
        if (not isinstance(item, dict) or set(item) != set(Contract.__dataclass_fields__)
                or not all(isinstance(value, str) and value for value in item.values())):
            raise EngineeringError("Invalid architectural contract")
        from .policy import safe_path
        for key in ("implementation_file", "protocol_file", "consumer_file"):
            safe_path(item[key])
        result.append(Contract(**item))
    return tuple(result)


class Standards:
    def check(self, roots: tuple[Path, Path], specification: tuple[
            tuple[str, ...], tuple[Contract, ...], tuple[str, ...]]) -> None:
        baseline, candidate = roots
        changed, contracts, exceptions = specification
        indexed = {(c.implementation_file, c.implementation): c for c in contracts}
        for name in changed:
            if not name.endswith(".py"):
                continue
            existing = classes(baseline, name)
            for class_name, node in classes(candidate, name).items():
                if node.end_lineno is None or node.end_lineno - node.lineno + 1 > 100:
                    raise EngineeringError("Class exceeds 100 lines: " + name + ":" + class_name)
                if (class_name not in existing and methods(node) and not protocol(node)
                        and name + ":" + class_name not in exceptions):
                    if (name, class_name) not in indexed:
                        raise EngineeringError("Missing new behavioural contract: " + class_name)
        for contract in contracts:
            self._contract(candidate, contract)

    def _contract(self, root: Path, contract: Contract) -> None:
        impl = classes(root, contract.implementation_file).get(contract.implementation)
        iface = classes(root, contract.protocol_file).get(contract.protocol)
        consumer = classes(root, contract.consumer_file).get(contract.consumer)
        if (impl is None or iface is None or consumer is None or not protocol(iface)
                or not methods(iface) or not methods(iface) <= methods(impl)):
            raise EngineeringError("Unfulfilled Protocol: " + contract.protocol)
        constructors = [node for node in consumer.body if isinstance(node, ast.FunctionDef)
                        and node.name == "__init__"]
        if not any(injected_and_used(consumer, node, contract.protocol) for node in constructors):
            raise EngineeringError("Consumer does not use injected Protocol: " + contract.consumer)


def injected_and_used(consumer: ast.ClassDef, constructor: ast.FunctionDef, name: str) -> bool:
    """Check that the annotated constructor dependency is actually stored and used."""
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
    return any(isinstance(item, ast.Attribute) and item.attr in stored
               and isinstance(item.ctx, ast.Load) and isinstance(item.value, ast.Name)
               and item.value.id == "self"
               for method in consumer.body if isinstance(method, (ast.FunctionDef,
                   ast.AsyncFunctionDef)) and method.name != "__init__"
               for item in ast.walk(method))
