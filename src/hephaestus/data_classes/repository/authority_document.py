from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AuthorityDocument:
    path: str
    content: str
