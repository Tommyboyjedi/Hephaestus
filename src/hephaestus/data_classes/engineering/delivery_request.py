from dataclasses import dataclass
from pathlib import Path

from hephaestus.data_classes.architecture.contract import Contract
from hephaestus.data_classes.engineering.job import Job
from hephaestus.data_classes.reports.evidence_context import EvidenceContext
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.repository.checkpoint import Checkpoint
from hephaestus.data_classes.repository.manifest import Manifest
from hephaestus.interfaces.repository.journal_port import JournalPort
from hephaestus.interfaces.repository.workspace_port import WorkspacePort


@dataclass(frozen=True)
class DeliveryRequest:
    job: Job
    journal: JournalPort
    workspace: WorkspacePort
    baseline: Path
    root: Path
    contracts: tuple[Contract, ...]
    frozen: Manifest
    scope: tuple[str, ...]
    context: EvidenceContext
    test_baseline: Checkpoint | None = None
    test_proposal: FileProposal | None = None
    test_revision: int = 0
