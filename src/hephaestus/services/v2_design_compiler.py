import hashlib
import json
import keyword
import re
from dataclasses import asdict, replace

from hephaestus.data_classes.architecture.binding import Binding
from hephaestus.data_classes.architecture.registry import Registry
from hephaestus.data_classes.architecture.v2_design_artifacts import V2DesignArtifacts
from hephaestus.data_classes.architecture.v2_design_request import V2DesignRequest
from hephaestus.data_classes.architecture.v2_design_services import V2DesignServices
from hephaestus.data_classes.architecture.v2_existing_source_files import V2ExistingSourceFiles
from hephaestus.data_classes.architecture.v2_symbol_declaration import V2SymbolDeclaration
from hephaestus.data_classes.reports.file_change import FileChange
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.validation.registry_port import RegistryPort


class V2DesignCompiler:
    def __init__(self, registry: RegistryPort, services: V2DesignServices) -> None:
        self.registry = registry
        self.services = services

    def compile(self, request: V2DesignRequest) -> V2DesignArtifacts:
        policy = request.policy
        if request.existing is not None:
            registry_text = self._verified(request, "architecture.json")
            pinned = V2ExistingSourceFiles(self.registry.decode(registry_text), registry_text,
                                           self._verified(request, request.target))
            return self.services.existing.prepare(request, pinned)
        if policy.matches("architecture.json", policy.immutable) or "architecture.json" in policy.authority:
            raise EngineeringError("V2 registry is explicitly protected")
        previous = self.registry.decode(self._verified(request, "architecture.json"))
        binding = self._binding(previous, request)
        identity = self._target(request)
        if identity in {item.implementation for item in previous.bindings} | {
                item.name for item in previous.exceptions} | {item.port for item in previous.bindings}:
            raise EngineeringError("V2 implementation identity conflicts with existing registry")
        index = self.registry.index(request.root)
        protocol_module, _, name = binding.port.rpartition(".")
        modules = {protocol_module, binding.consumer_module, binding.implementation.rpartition(".")[0],
                   *(site.module for site in binding.additional_consumers)}
        for module in modules:
            entries = tuple(item for item in index.modules if item.name == module)
            if len(entries) != 1:
                raise EngineeringError("V2 existing binding references missing or ambiguous source: " + module)
            relative = request.policy.safe_path(entries[0].path)
            package = request.policy.safe_path(request.package_root)
            if not relative.is_relative_to(package) or ".".join(
                    relative.relative_to(package).with_suffix("").parts) != module:
                raise EngineeringError("V2 existing binding is outside the verified single package")
            self._verified(request, entries[0].path)
        protocol = next(item for item in index.modules if item.name == protocol_module)
        shape = self.services.shapes.extract(self._verified(request, protocol.path), name)
        updated = Registry((*previous.bindings, replace(binding, implementation=identity)), previous.exceptions)
        serialized = json.dumps(asdict(updated), indent=2, ensure_ascii=False) + "\n"
        if len(serialized.encode()) > policy.limits.file_bytes:
            raise EngineeringError("V2 registry exceeds configured file size")
        symbol = V2SymbolDeclaration(request.target, request.choice.class_name, shape.methods)
        methods = "\n\n".join("    " + signature + "\n        raise NotImplementedError"
                             for signature in shape.signatures)
        scaffold = f"class {symbol.name}:\n{methods}\n"
        compile(scaffold, request.target, "exec")
        base = V2DesignArtifacts(updated, FileChange("architecture.json", serialized), symbol,
                                 FileChange(request.target, scaffold))
        return self.services.composition.compose(request, base) if request.composition is not None else base

    def _binding(self, registry: Registry, request: V2DesignRequest) -> Binding:
        identity, prefix = request.choice.existing_implementation, ""
        if request.import_root is not None:
            package = request.policy.safe_path(request.package_root)
            relative = package
            if request.import_root != ".":
                root = request.policy.safe_path(request.import_root)
                if not package.is_relative_to(root):
                    raise EngineeringError("V2 import root does not contain approved package")
                relative = package.relative_to(root)
            prefix = ".".join(relative.parts)
        matches = tuple(item for item in registry.bindings if item.implementation == identity
                        or (prefix and identity == prefix + "." + item.implementation))
        if len(matches) != 1:
            raise EngineeringError("V2 choice must select one existing registered implementation")
        return matches[0]

    def _target(self, request: V2DesignRequest) -> str:
        policy = request.policy
        target = policy.safe_path(request.target)
        package = policy.safe_path(request.package_root)
        path = request.root / target
        if (request.target not in request.approved_source_paths or not policy.matches(request.target, policy.source)
                or policy.is_protected(request.target) or path.exists() or request.manifest.contains(request.target)
                or path.is_symlink() or any(parent.is_symlink() for parent in path.parents)):
            raise EngineeringError("V2 scaffold requires an approved absent implementation path")
        if not target.is_relative_to(package) or target.suffix != ".py":
            raise EngineeringError("V2 implementation path is outside approved package")
        parts = target.relative_to(package).with_suffix("").parts
        name = request.choice.class_name
        snake = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", name)).lower()
        if (len(parts) < 2 or parts[0] != "services" or parts[-1] != snake
                or not name[:1].isupper() or any(not part.isidentifier() or keyword.iskeyword(part)
                                                for part in (*parts, name))):
            raise EngineeringError("V2 implementation class must match an ordinary service module")
        return ".".join((*parts, name))

    def _verified(self, request: V2DesignRequest, name: str) -> str:
        path = request.root / request.policy.safe_path(name)
        if (not path.is_file() or path.is_symlink() or any(parent.is_symlink() for parent in path.parents)):
            raise EngineeringError("V2 design requires regular verified source: " + name)
        content = path.read_bytes()
        if request.manifest.get(name) != hashlib.sha256(content).hexdigest():
            raise EngineeringError("V2 design source differs from verified manifest: " + name)
        return content.decode("utf-8")

