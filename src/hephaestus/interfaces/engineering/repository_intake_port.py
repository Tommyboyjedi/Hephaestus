from typing import Protocol

from hephaestus.data_classes.engineering.normalization_request import NormalizationRequest
from hephaestus.data_classes.reports.evidence_context import EvidenceContext
from hephaestus.data_classes.reports.review import Review


class RepositoryIntakePort(Protocol):
    def inspect(self, request: NormalizationRequest) -> EvidenceContext: ...
    def review(self, request: NormalizationRequest, context: EvidenceContext) -> Review: ...
