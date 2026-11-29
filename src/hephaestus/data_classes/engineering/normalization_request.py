from dataclasses import dataclass

from hephaestus.data_classes.engineering.job import Job
from hephaestus.data_classes.reports.evidence_context import EvidenceContext
from hephaestus.data_classes.repository.prepared_repository import PreparedRepository
from hephaestus.interfaces.repository.journal_port import JournalPort
from hephaestus.interfaces.repository.workspace_port import WorkspacePort


@dataclass(frozen=True)
class NormalizationRequest:
    job: Job
    prepared: PreparedRepository
    journal: JournalPort
    workspace: WorkspacePort
    context: EvidenceContext
