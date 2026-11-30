from dataclasses import dataclass

from hephaestus.data_classes.engineering.delivery_request import DeliveryRequest
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.repository.checkpoint import Checkpoint
from hephaestus.enums.role import Role


@dataclass(frozen=True)
class RefactorRequest:
    delivery: DeliveryRequest
    role: Role
    baseline: Checkpoint
    proposal: FileProposal
