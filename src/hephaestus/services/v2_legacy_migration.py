import ast
import json
from dataclasses import asdict

from hephaestus.data_classes.architecture.binding import Binding
from hephaestus.data_classes.architecture.registry import Registry
from hephaestus.data_classes.architecture.v2_legacy_consumer_request import V2LegacyConsumerRequest
from hephaestus.data_classes.engineering.v2_campaign_request import V2CampaignRequest
from hephaestus.data_classes.engineering.v2_legacy_migration_services import (
    V2LegacyMigrationServices,
)
from hephaestus.data_classes.reports.file_change import FileChange
from hephaestus.exceptions.engineering_error import EngineeringError


class V2LegacyMigration:
    def __init__(self, services: V2LegacyMigrationServices) -> None:
        self.services = services

    def compile(self, request: V2CampaignRequest) -> tuple[FileChange, ...]:
        approval = request.normalization_approval
        if approval is None or approval.target.migration is None or approval.target.existing_binding is not None:
            raise EngineeringError("V2 legacy migration requires exclusive explicit authority")
        target, plan = approval.target, approval.target.migration
        paths = (target.path, plan.consumer_path, plan.protocol_path)
        policy = request.policy
        if (len(set(paths)) != 3 or any(not policy.matches(path, policy.source) or policy.is_protected(path)
                                        for path in paths)
                or policy.matches("architecture.json", policy.immutable) or "architecture.json" in policy.authority
                or not request.baseline.contains("architecture.json")
                or not request.baseline.contains(plan.consumer_path) or request.baseline.contains(plan.protocol_path)
                or (request.root / policy.safe_path(plan.protocol_path)).exists()
                or not (request.root / plan.protocol_path).parent.is_dir()):
            raise EngineeringError("V2 legacy migration exceeds approved artifact authority")
        implementation, consumer, port = (self._module(request, path) for path in paths)
        identity, port_identity = implementation + "." + target.authority.class_name, port + "." + plan.protocol_name
        registry = self.services.registry.load(request.root)
        registered = {item.implementation for item in registry.bindings} | {
            item.port for item in registry.bindings} | {item.name for item in registry.exceptions}
        if (identity in registered or port_identity in registered or consumer + "." + plan.consumer_name not in registered
                or target.finding != "Unregistered class: " + identity
                or not port.startswith("interfaces.") or not plan.protocol_name.isidentifier()):
            raise EngineeringError("V2 legacy migration identities are not approved ordinary boundaries")
        tree = ast.parse((request.root / target.path).read_text(encoding="utf-8"))
        classes = tuple(node for node in tree.body if isinstance(node, ast.ClassDef))
        if (len(classes) != 1 or classes[0].name != target.authority.class_name
                or classes[0].bases or classes[0].decorator_list):
            raise EngineeringError("V2 legacy migration requires an ordinary existing implementation")
        names = target.authority.methods
        methods = tuple(node for node in classes[0].body if isinstance(node, ast.FunctionDef) and node.name in names)
        if not names or tuple(node.name for node in methods) != names or any(
                node.returns is None or node.decorator_list or node.type_params for node in methods):
            raise EngineeringError("V2 legacy migration requires ordered supported public methods")
        declarations = "\n\n".join(f"    def {node.name}({ast.unparse(node.args)}) -> {ast.unparse(node.returns)}: ..."
                                     for node in methods if node.returns is not None)
        protocol = f"from typing import Protocol\n\n\nclass {plan.protocol_name}(Protocol):\n{declarations}\n"
        shape = self.services.shapes.extract(protocol, plan.protocol_name)
        if shape.methods != names:
            raise EngineeringError("V2 legacy migration Protocol differs from approved methods")
        result = self.services.consumer.compile(V2LegacyConsumerRequest(
            plan, (request.root / plan.consumer_path).read_bytes().decode("utf-8"), target.authority.class_name,
            self._import(request, target.path), self._import(request, plan.protocol_path)))
        binding = Binding(identity, port_identity, consumer, result.receiver,
                          (consumer + "." + plan.consumer_name + ".__init__." + plan.parameter,))
        updated = Registry((*registry.bindings, binding), registry.exceptions)
        serialized = json.dumps(asdict(updated), indent=2, ensure_ascii=False) + "\n"
        return (FileChange(plan.protocol_path, protocol), result.change, FileChange("architecture.json", serialized))

    def _module(self, request: V2CampaignRequest, path: str) -> str:
        relative, package = request.policy.safe_path(path), request.policy.safe_path(request.package_root)
        if not relative.is_relative_to(package) or relative.suffix != ".py":
            raise EngineeringError("V2 legacy migration path is outside approved Python package")
        parts = relative.relative_to(package).with_suffix("").parts
        if not parts or any(not part.isidentifier() for part in parts):
            raise EngineeringError("V2 legacy migration invalid module identity")
        return ".".join(parts)

    def _import(self, request: V2CampaignRequest, path: str) -> str:
        relative = request.policy.safe_path(path)
        if request.import_root != ".":
            prefix = request.policy.safe_path(request.import_root)
            if not relative.is_relative_to(prefix):
                raise EngineeringError("V2 legacy migration invalid import root")
            relative = relative.relative_to(prefix)
        return ".".join(relative.with_suffix("").parts)
