from typing import Protocol

from hephaestus.data_classes.engineering.delivery_request import DeliveryRequest
from hephaestus.data_classes.reports.compliance_report import ComplianceReport


class CandidateChecksPort(Protocol):
    def tests(self, request: DeliveryRequest, paths: tuple[str, ...]) -> ComplianceReport: ...
    def source(self, request: DeliveryRequest) -> ComplianceReport: ...
