from dataclasses import dataclass
from pathlib import Path

from hephaestus.data_classes.repository.indexed_file import IndexedFile
from hephaestus.data_classes.repository.manifest import Manifest


@dataclass(frozen=True)
class RepositoryContext:
    root: Path
    manifest: Manifest
    entries: tuple[IndexedFile, ...]
    text: str = ""
    delivered: tuple[tuple[str, int], ...] = ()
    catalogued: tuple[str, ...] = ()
    searches: tuple[str, ...] = ()
    requests: int = 0
