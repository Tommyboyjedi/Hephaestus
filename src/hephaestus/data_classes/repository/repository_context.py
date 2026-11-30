from dataclasses import dataclass


@dataclass(frozen=True)
class RepositoryContext:
    complete: bool
    text: str
