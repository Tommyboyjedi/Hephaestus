from dataclasses import dataclass
from pathlib import Path

from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.reports.evidence_context import EvidenceContext
from hephaestus.enums.role import Role
from hephaestus.interfaces.repository.journal_port import JournalPort
from hephaestus.interfaces.repository.workspace_port import WorkspacePort


@dataclass(frozen=True)
class RoleRequest:
    role: Role
    root: Path
    journal: JournalPort
    evidence: EvidenceContext
    policy: Policy
    workspace: WorkspacePort
