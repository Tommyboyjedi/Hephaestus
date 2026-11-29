from pathlib import Path
from typing import Protocol

from hephaestus.data_classes.engineering.job import Job
from hephaestus.data_classes.repository.authority_documents import AuthorityDocuments
from hephaestus.data_classes.repository.prepared_repository import PreparedRepository


class RepositoryPort(Protocol):
    def prepare(self, job: Job) -> PreparedRepository: ...
    def diff(self, baseline: Path, candidate: Path) -> str: ...
    def authority(self, baseline: Path, paths: tuple[str, ...]) -> AuthorityDocuments: ...
