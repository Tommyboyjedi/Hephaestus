from typing import Protocol

from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.review_claim import ReviewClaim
from hephaestus.enums.failure_kind import FailureKind


class ReviewAuditFactsPort(Protocol):
    def check(self, request: RoleRequest, claim: ReviewClaim) -> tuple[FailureKind, str]: ...
