from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ValueException:
    name: str
    reason: str
    methods: tuple[str, ...]
