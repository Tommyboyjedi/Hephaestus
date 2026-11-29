from __future__ import annotations

from pathlib import Path
from typing import Protocol

from hephaestus.data_classes.repository.manifest import Manifest


class InventoryPort(Protocol):
    def scan(self, root: Path) -> Manifest: ...
