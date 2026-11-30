from dataclasses import dataclass


@dataclass(frozen=True)
class IndexedFile:
    path: str
    terms: frozenset[str]
    symbols: tuple[str, ...]
    characters: int
    textual: bool
