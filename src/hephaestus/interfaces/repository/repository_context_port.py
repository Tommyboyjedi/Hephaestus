from pathlib import Path
from typing import Protocol

from hephaestus.data_classes.repository.repository_context import RepositoryContext


class RepositoryContextPort(Protocol):
    def collect(self, root: Path) -> RepositoryContext: ...
