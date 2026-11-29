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
        if not any(arg.annotation is not None and base_name(arg.annotation) == contract.protocol
                   for node in constructors for arg in (*node.args.posonlyargs, *node.args.args,
                                                        *node.args.kwonlyargs)):
            raise EngineeringError("Consumer lacks injected Protocol: " + contract.consumer)
