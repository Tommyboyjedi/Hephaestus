from dataclasses import dataclass


@dataclass(frozen=True)
class SourceCitation:
    path: str
    excerpt: str
