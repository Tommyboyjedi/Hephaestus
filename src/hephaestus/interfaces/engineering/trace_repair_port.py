from typing import Protocol

from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.evidence_context import EvidenceContext
from hephaestus.data_classes.reports.role_response import RoleResponse


class TraceRepairPort(Protocol):
    def prepare(self, evidence: EvidenceContext, response: RoleResponse) -> EvidenceContext: ...
    def resolve(self, request: RoleRequest, response: RoleResponse) -> RoleResponse: ...
