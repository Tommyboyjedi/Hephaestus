from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ProcessOutput:
    code: int
    stdout: str
    stderr: str
