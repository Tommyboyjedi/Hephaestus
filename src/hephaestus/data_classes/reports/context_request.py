from dataclasses import dataclass


@dataclass(frozen=True)
class ContextRequest:
    path: str = ""
    offset: int = 0
    search: str = ""
