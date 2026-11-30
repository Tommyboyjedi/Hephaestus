from typing import Protocol

from hephaestus.data_classes.engineering.delivery_request import DeliveryRequest
from hephaestus.data_classes.reports.evidence_context import EvidenceContext
from hephaestus.data_classes.reports.implementation_result import ImplementationResult


class StepDeliveryPort(Protocol):
    def apply(self, request: DeliveryRequest, context: EvidenceContext) -> ImplementationResult: ...
