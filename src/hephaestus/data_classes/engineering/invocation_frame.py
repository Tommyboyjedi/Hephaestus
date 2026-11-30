from dataclasses import dataclass

from hephaestus.data_classes.repository.repository_context import RepositoryContext


@dataclass(frozen=True)
class InvocationFrame:
    context: RepositoryContext
    timeout: int
