from dataclasses import dataclass
from pathlib import Path

from hephaestus.data_classes.repository.manifest import Manifest
from hephaestus.data_classes.verification.command_result import CommandResult


@dataclass(frozen=True)
class V2DiagnosticRequest:
    root: Path
    manifest: Manifest
    tool: str
    result: CommandResult
    max_bytes: int
