from typing import Protocol

from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.reports.review import Review
from hephaestus.enums.failure_kind import FailureKind


class ReviewFactsPort(Protocol):
    def check(self, request: RoleRequest, review: Review) -> tuple[FailureKind, str] | None: ...
