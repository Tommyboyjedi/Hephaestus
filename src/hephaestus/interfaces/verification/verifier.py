from __future__ import annotations

from pathlib import Path
from typing import Protocol

from hephaestus.data_classes.verification.command_result import CommandResult


class Verifier(Protocol):
    def execute(self, command: tuple[str, ...], workspace: Path) -> CommandResult: ...
