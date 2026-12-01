from typing import Protocol

from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.evidence_context import EvidenceContext
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.enums.failure_kind import FailureKind


class SubmissionPort(Protocol):
    def context(self, request: RoleRequest) -> EvidenceContext: ...
    def prepare(self, request: RoleRequest, response: RoleResponse) -> RoleResponse: ...
    def validate(self, request: RoleRequest, response: RoleResponse) -> tuple[FailureKind, str] | None: ...
