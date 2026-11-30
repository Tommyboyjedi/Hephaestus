import ast
from dataclasses import replace
from pathlib import Path

from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.architecture.binding import Binding
from hephaestus.data_classes.architecture.class_index import ClassIndex
from hephaestus.data_classes.architecture.contract import Contract
from hephaestus.data_classes.architecture.registry import Registry
from hephaestus.data_classes.reports.architect_plan import ArchitectPlan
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

    def prepare(self, root: Path, plan: ArchitectPlan) -> ArchitectPlan:
        for path in plan.source_paths:
            Policy.safe_path(path)
        names = self.registry.module_names(root, plan.source_paths)
        registry = self.registry.load(root)
        source = self.registry.index(root)
        contracts = tuple(self._canonical(contract, names) for contract in plan.contracts)
        if len({(item.implementation_file, item.implementation) for item in contracts}) != len(contracts):
            raise EngineeringError("Duplicate implementation contract in Architect plan")
        for contract in contracts:
            self._binding(contract, (registry, names))
            for path, symbol in ((contract.implementation_file, contract.implementation),
                                 (contract.protocol_file, contract.protocol),
                                 (contract.consumer_file, contract.consumer)):
                if path not in plan.source_paths and source.class_node(dict(names)[path] + "." + symbol) is None:
                    raise EngineeringError("Architect contract class absent outside planned scope: " + path + ":" + symbol)
        return replace(plan, contracts=contracts)

    def check(self, root: Path, contract: Contract) -> Contract:
        source = self.registry.index(root)
        names = tuple((item.path, item.name) for item in source.modules)
        contract = self._canonical(contract, names)
        binding = self._binding(contract, (self.registry.load(root), names))
        consumer = dict(names)[contract.consumer_file]
        if source.class_node(consumer + "." + contract.consumer) is None:
            raise EngineeringError("Architect contract consumer class missing: " + contract.consumer)
        errors = self.bindings.check(binding, source)
        if errors:
            raise EngineeringError("; ".join(errors))
        return contract

    def _canonical(self, contract: Contract, names: tuple[tuple[str, str], ...]) -> Contract:
        return replace(contract,
            implementation=self._symbol((contract.implementation_file, contract.implementation), names),
            protocol=self._symbol((contract.protocol_file, contract.protocol), names),
            consumer=self._symbol((contract.consumer_file, contract.consumer), names))

    def _symbol(self, reference: tuple[str, str], names: tuple[tuple[str, str], ...]) -> str:
        path, symbol = reference
        Policy.safe_path(path)
        module = dict(names).get(path)
        if module is None:
            raise EngineeringError("Architect contract path absent from source and approved plan: " + path)
        if symbol.startswith(module + "."):
            symbol = symbol[len(module) + 1:]
        if not symbol.isidentifier():
            raise EngineeringError("Architect contract symbol does not match module " + module + ": " + reference[1])
        return symbol

    def _binding(self, contract: Contract, evidence: tuple[Registry, tuple[tuple[str, str], ...]]) -> Binding:
        registry, names = evidence
        modules = dict(names)
        implementation = modules[contract.implementation_file] + "." + contract.implementation
        interface = modules[contract.protocol_file] + "." + contract.protocol
        consumer = modules[contract.consumer_file]
        matching = [item for item in registry.bindings
                    if item.implementation == implementation and item.port == interface
                    and (item.consumer_module == consumer or any(
                        site.module == consumer for site in item.additional_consumers))]
        if len(matching) != 1:
            raise EngineeringError("Architect contract not registered: " + implementation)
        return matching[0]

    def exempt(self, root: Path, identity: tuple[str, str]) -> bool:
        path, symbol = identity
        source = self.registry.index(root)
        module = next((item.name for item in source.modules if item.path == path), "")
        return any(entry.name == module + "." + symbol and self.bindings.exception_valid(entry, source)
                   for entry in self.registry.load(root).exceptions)
