from dataclasses import dataclass
from pathlib import Path

from hephaestus.interfaces.repository.journal_port import JournalPort


@dataclass(frozen=True)
class V2VerificationRequest:
    root: Path
    journal: JournalPort
    command: tuple[str, ...]
