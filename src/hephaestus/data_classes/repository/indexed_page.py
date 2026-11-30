from dataclasses import dataclass


@dataclass(frozen=True)
class IndexedPage:
    offset: int
    terms: frozenset[str]
