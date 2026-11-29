from typing import Protocol

from hephaestus.data_classes.engineering.delivery_request import DeliveryRequest
from hephaestus.data_classes.reports.evidence_context import EvidenceContext


class StepDeliveryPort(Protocol):
    def apply(self, request: DeliveryRequest, context: EvidenceContext) -> str: ...
