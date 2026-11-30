from dataclasses import dataclass

from hephaestus.data_classes.reports.behaviour import Behaviour
from hephaestus.data_classes.reports.feedback import Feedback
from hephaestus.data_classes.reports.request_span import RequestSpan
from hephaestus.data_classes.reports.role_failure import RoleFailure
from hephaestus.data_classes.repository.authority_documents import AuthorityDocuments


@dataclass(frozen=True)
class SubdivisionCommission:
    active_behaviour: Behaviour
    parent_request_spans: tuple[RequestSpan, ...]
    inherited_constraints: tuple[RequestSpan, ...]
    approved_project_policy: AuthorityDocuments
    subdivision_failure: RoleFailure
    feedback: Feedback | None
    report_correction: str
