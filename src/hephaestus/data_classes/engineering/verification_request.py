from dataclasses import dataclass
from pathlib import Path

from hephaestus.interfaces.repository.journal_port import JournalPort


@dataclass(frozen=True)
class VerificationRequest:
    root: Path
    journal: JournalPort
    command: tuple[str, ...]
    test_paths: tuple[str, ...] = ()
    allow_satisfied: bool = False
    require_green: bool = False
