from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from hephaestus.enums.role import Role


@dataclass(frozen=True)
class Assignment:
    role: Role
    workspace: Path
    prompt: str
    artifact: Path
    phase: str = "assignment"
    context_hint: str = ""
    controller_correction: bool = False
