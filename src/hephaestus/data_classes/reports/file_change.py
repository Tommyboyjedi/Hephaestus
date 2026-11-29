from dataclasses import dataclass


@dataclass(frozen=True)
class FileChange:
    path: str
    content: str | None
