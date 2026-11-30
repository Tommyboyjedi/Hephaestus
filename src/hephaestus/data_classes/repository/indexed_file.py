from dataclasses import dataclass

from hephaestus.data_classes.repository.indexed_page import IndexedPage


@dataclass(frozen=True)
class IndexedFile:
    path: str
    terms: frozenset[str]
    symbols: tuple[str, ...]
    characters: int
    textual: bool
    pages: tuple[IndexedPage, ...] = ()
