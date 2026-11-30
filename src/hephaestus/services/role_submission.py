from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.engineering.submission_services import SubmissionServices
from hephaestus.data_classes.reports.architect_plan import ArchitectPlan
from hephaestus.data_classes.reports.behaviour_specification import BehaviourSpecification
from hephaestus.data_classes.reports.escalation import Escalation
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.rejected_report import RejectedReport
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.enums.failure_kind import FailureKind
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError


class RoleSubmission:
    def __init__(self, services: SubmissionServices) -> None:
        self.services = services

    def validate(self, request: RoleRequest, response: RoleResponse) -> tuple[FailureKind, str] | None:
        if isinstance(response, RejectedReport):
            return FailureKind.REPORT, response.diagnostic
        try:
            if not isinstance(response, Escalation):
                self.services.reports.validate_report((request.role, request.evidence.phase), response)
                self._validate_trace(request, response)
                if (request.evidence.active_behaviour is not None
                        and isinstance(response, ArchitectPlan) and response.steps):
                    raise EngineeringError("Only Specificator may subdivide a focused behaviour")
        except EngineeringError as error:
            return FailureKind.REPORT, str(error)
        try:
            self.services.authority.escalation(request.role, response)
            if (request.role == Role.TESTER and request.evidence.active_behaviour is not None
                    and isinstance(response, FileProposal) and request.evidence.phase in
                    ("test_design", "test_functional", "test_refactor")):
                self.services.focused_tests.validate(request, response)
            else:
                self.services.authority.validate_submission(request, response)
        except EngineeringError as error:
            return FailureKind.AUTHORITY, str(error)
        return self.services.facts.check(request, response) if isinstance(response, Review) else None

    def _validate_trace(self, request: RoleRequest, response: RoleResponse) -> None:
        if request.evidence.phase == "behaviour_split" and isinstance(response, BehaviourSpecification):
            self.services.hierarchy.expand(request, response)
        else:
            self.services.traceability.validate(request, response)
