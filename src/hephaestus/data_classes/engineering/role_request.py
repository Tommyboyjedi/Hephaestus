from dataclasses import dataclass
from pathlib import Path

from hephaestus.data_classes.reports.evidence_context import EvidenceContext
from hephaestus.enums.role import Role
from hephaestus.interfaces.repository.journal_port import JournalPort


@dataclass(frozen=True)
class RoleRequest:
    role: Role
    root: Path
    journal: JournalPort
    evidence: EvidenceContext
