from pathlib import Path
from typing import Protocol

from hephaestus.data_classes.reports.context_request import ContextRequest
from hephaestus.data_classes.repository.indexed_file import IndexedFile
from hephaestus.data_classes.repository.manifest import Manifest


class RepositoryIndexPort(Protocol):
    def build(self, root: Path, manifest: Manifest) -> tuple[IndexedFile, ...]: ...
    def rank(self, entries: tuple[IndexedFile, ...], query: str) -> tuple[IndexedFile, ...]: ...
    def rank_pages(self, entries: tuple[IndexedFile, ...], query: str) -> tuple[ContextRequest, ...]: ...
