from typing import Protocol

from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.evidence_context import EvidenceContext
from hephaestus.data_classes.reports.oracle_decision import OracleDecision
from hephaestus.data_classes.reports.test_assessment import TestAssessment


class OracleReviewPort(Protocol):
    def context(self, request: RoleRequest) -> EvidenceContext: ...
    def assess(self, request: RoleRequest, decision: OracleDecision) -> TestAssessment: ...
