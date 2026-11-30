from typing import Protocol

from hephaestus.data_classes.engineering.normalization_request import NormalizationRequest
from hephaestus.data_classes.reports.evidence_context import EvidenceContext


class RepositoryIntakePort(Protocol):
    def inspect(self, request: NormalizationRequest) -> EvidenceContext: ...
