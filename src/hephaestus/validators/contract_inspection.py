import ast
from pathlib import Path

from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.architecture.class_index import ClassIndex
from hephaestus.data_classes.architecture.contract import Contract
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.validation.binding_audit_port import BindingAuditPort
from hephaestus.interfaces.validation.registry_port import RegistryPort


class ContractInspection:
    def __init__(self, registry: RegistryPort, bindings: BindingAuditPort) -> None:
        self.registry = registry
        self.bindings = bindings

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

    def check(self, root: Path, contract: Contract) -> None:
        source = self.registry.index(root)
        modules = {item.path: item.name for item in source.modules}
        implementation = modules.get(contract.implementation_file, "") + "." + contract.implementation
        interface = modules.get(contract.protocol_file, "") + "." + contract.protocol
        consumer = modules.get(contract.consumer_file, "")
        matching = [item for item in self.registry.load(root).bindings
                    if item.implementation == implementation and item.port == interface
                    and (item.consumer_module == consumer or any(
                        site.module == consumer for site in item.additional_consumers))]
        if len(matching) != 1 or source.class_node(consumer + "." + contract.consumer) is None:
            raise EngineeringError("Architect contract not registered: " + implementation)
        errors = self.bindings.check(matching[0], source)
        if errors:
            raise EngineeringError("; ".join(errors))

    def exempt(self, root: Path, identity: tuple[str, str]) -> bool:
        path, symbol = identity
        source = self.registry.index(root)
        module = next((item.name for item in source.modules if item.path == path), "")
        return any(entry.name == module + "." + symbol and self.bindings.exception_valid(entry, source)
                   for entry in self.registry.load(root).exceptions)
