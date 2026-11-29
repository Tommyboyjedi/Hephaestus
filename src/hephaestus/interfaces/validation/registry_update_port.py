from pathlib import Path
from typing import Protocol

from hephaestus.data_classes.engineering.registry_update_request import RegistryUpdateRequest


class RegistryUpdatePort(Protocol):
    def apply(self, root: Path, request: RegistryUpdateRequest) -> None: ...
