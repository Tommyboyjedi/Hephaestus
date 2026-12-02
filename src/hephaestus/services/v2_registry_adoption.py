import ast
import json
from dataclasses import asdict, replace

from hephaestus.data_classes.architecture.registry import Registry
from hephaestus.data_classes.engineering.v2_campaign_request import V2CampaignRequest
from hephaestus.data_classes.reports.file_change import FileChange
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.v2_protocol_shape_port import V2ProtocolShapePort
from hephaestus.interfaces.validation.registry_port import RegistryPort


class V2RegistryAdoption:
    def __init__(self, registry: RegistryPort, shapes: V2ProtocolShapePort) -> None:
        self.registry = registry
        self.shapes = shapes

    def compile(self, request: V2CampaignRequest) -> FileChange:
        approval = request.normalization_approval
        if approval is None or approval.target.existing_binding is None:
            raise EngineeringError("V2 registry adoption requires explicit binding authority")
        target, policy = approval.target, request.policy
        relative, package = policy.safe_path(target.path), policy.safe_path(request.package_root)
        if (not relative.is_relative_to(package) or relative.suffix != ".py"
                or not policy.matches(target.path, policy.source) or policy.is_protected(target.path)
                or not request.baseline.contains(target.path) or not request.baseline.contains("architecture.json")
                or policy.matches("architecture.json", policy.immutable) or "architecture.json" in policy.authority):
            raise EngineeringError("V2 registry adoption exceeds approved authority")
        identity = ".".join((*relative.relative_to(package).with_suffix("").parts, target.authority.class_name))
        registry = self.registry.load(request.root)
        registered = {item.implementation for item in registry.bindings} | {
            item.port for item in registry.bindings} | {item.name for item in registry.exceptions}
        choices = tuple(item for item in registry.bindings if item.implementation == target.existing_binding)
        if (identity in registered or len(choices) != 1
                or target.finding != "Unregistered class: " + identity):
            raise EngineeringError("V2 registry adoption requires one unregistered class and existing binding")
        binding = choices[0]
        index = self.registry.index(request.root)
        modules = tuple(item for item in index.modules if item.name == identity.rpartition(".")[0])
        node = index.class_node(identity)
        port_module, _, name = binding.port.rpartition(".")
        ports = tuple(item for item in index.modules if item.name == port_module)
        if (len(modules) != 1 or modules[0].path != target.path or node is None
                or node.bases or node.decorator_list or len(ports) != 1
                or not policy.safe_path(ports[0].path).is_relative_to(package)
                or not request.baseline.contains(ports[0].path)):
            raise EngineeringError("V2 registry adoption requires existing ordinary class and verified Protocol")
        shape = self.shapes.extract((request.root / ports[0].path).read_text(encoding="utf-8"), name)
        if target.authority.methods != shape.methods or self._signatures(node, shape.methods) != shape.signatures:
            raise EngineeringError("V2 registry adoption class signatures differ from approved Protocol")
        updated = Registry((*registry.bindings, replace(binding, implementation=identity)), registry.exceptions)
        content = json.dumps(asdict(updated), indent=2, ensure_ascii=False) + "\n"
        if len(content.encode()) > policy.limits.file_bytes:
            raise EngineeringError("V2 registry adoption exceeds file size")
        return FileChange("architecture.json", content)

    def _signatures(self, node: ast.ClassDef, names: tuple[str, ...]) -> tuple[str, ...]:
        methods = tuple(item for item in node.body if isinstance(item, ast.FunctionDef) and item.name in names)
        if len(methods) != len(names) or {item.name for item in methods} != set(names):
            raise EngineeringError("V2 registry adoption requires all approved methods")
        ordered = tuple(next(item for item in methods if item.name == name) for name in names)
        if any(item.returns is None or item.decorator_list or item.type_params for item in ordered):
            raise EngineeringError("V2 registry adoption requires ordinary typed methods")
        return tuple(f"def {item.name}({ast.unparse(item.args)}) -> {ast.unparse(item.returns)}:"
                     for item in ordered if item.returns is not None)
