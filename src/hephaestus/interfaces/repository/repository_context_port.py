from pathlib import Path
from typing import Protocol

from hephaestus.data_classes.reports.context_request import ContextRequest
from hephaestus.data_classes.repository.repository_context import RepositoryContext


class RepositoryContextPort(Protocol):
    def collect(self, root: Path, hint: str) -> RepositoryContext: ...
    def expand(self, context: RepositoryContext, request: ContextRequest) -> RepositoryContext: ...
