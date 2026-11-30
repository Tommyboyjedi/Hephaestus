from dataclasses import dataclass

from hephaestus.data_classes.engineering.delivery_request import DeliveryRequest
from hephaestus.data_classes.reports.compliance_report import ComplianceReport
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.repository.checkpoint import Checkpoint


@dataclass(frozen=True)
class RefactorState:
    delivery: DeliveryRequest
    proposal: FileProposal
    report: ComplianceReport
    checkpoint: Checkpoint
