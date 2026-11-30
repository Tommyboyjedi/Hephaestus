from __future__ import annotations

from pathlib import Path
from typing import Protocol

from hephaestus.data_classes.architecture.registry import Registry
from hephaestus.data_classes.architecture.source_index import SourceIndex


class RegistryPort(Protocol):
    def load(self, root: Path) -> Registry: ...
    def decode(self, text: str) -> Registry: ...
    def index(self, root: Path) -> SourceIndex: ...
    def module_names(self, root: Path, planned: tuple[str, ...]) -> tuple[tuple[str, str], ...]: ...
