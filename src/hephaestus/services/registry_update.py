from pathlib import Path

from hephaestus.data_classes.architecture.registry import Registry
from hephaestus.data_classes.engineering.registry_update_request import RegistryUpdateRequest
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.validation.registry_port import RegistryPort


class RegistryUpdate:
    def __init__(self, registry: RegistryPort) -> None:
        self.registry = registry

    def apply(self, root: Path, request: RegistryUpdateRequest) -> None:
        text = request.plan.architecture_manifest
        if not text:
            return
        policy = request.policy
        if policy.matches("architecture.json", policy.immutable) or "architecture.json" in policy.authority:
            raise EngineeringError("Architecture registry explicitly protected by requester")
        proposed = self.registry.decode(text)
        try:
            previous = self.registry.load(request.baseline)
        except (OSError, ValueError, TypeError, KeyError) as error:
            if request.preserve_existing:
                raise EngineeringError("Cannot establish existing registry integrity") from error
            previous = Registry((), ())
        if request.preserve_existing and (not set(previous.bindings) <= set(proposed.bindings)
                or not set(previous.exceptions) <= set(proposed.exceptions)):
            raise EngineeringError("Focused registry update must preserve existing bindings and exceptions")
        for entry in proposed.exceptions:
            if entry in previous.exceptions or not entry.methods:
                continue
            if entry.name not in policy.exceptions:
                raise EngineeringError("New method-bearing value exception requires requester approval: "
                                       + entry.name)
        path = root / "architecture.json"
        if path.is_symlink():
            raise EngineeringError("Invalid registry path")
        path.write_text(text, encoding="utf-8")
