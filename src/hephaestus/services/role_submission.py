from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.engineering.submission_services import SubmissionServices
from hephaestus.data_classes.reports.architect_plan import ArchitectPlan
from hephaestus.data_classes.reports.behaviour_specification import BehaviourSpecification
from hephaestus.data_classes.reports.escalation import Escalation
from hephaestus.data_classes.reports.evidence_context import EvidenceContext
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.oracle_decision import OracleDecision
from hephaestus.data_classes.reports.rejected_report import RejectedReport
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.data_classes.reports.test_assessment import TestAssessment
from hephaestus.data_classes.reports.test_logic import TestLogic
from hephaestus.enums.failure_kind import FailureKind
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError


class RoleSubmission:
    def __init__(self, services: SubmissionServices) -> None:
        self.services = services

    def context(self, request: RoleRequest) -> EvidenceContext:
        if request.role == Role.REVIEWER and request.evidence.phase == "oracle_review":
            return self.services.oracle.context(request)
        return request.evidence

    def prepare(self, request: RoleRequest, response: RoleResponse) -> RoleResponse:
        if isinstance(response, OracleDecision):
            if request.role != Role.REVIEWER or request.evidence.phase != "oracle_review":
                return RejectedReport("Oracle decisions are only authorized for independent oracle review")
            try:
                return self.services.oracle.assess(request, response)
            except EngineeringError as error:
                return RejectedReport(str(error))
        if request.evidence.phase == "oracle_review" and isinstance(response, TestAssessment):
            return RejectedReport("Return the four-field oracle decision, not a findings array")
        functional = request.role == Role.TESTER and request.evidence.phase == "test_functional"
        if isinstance(response, TestLogic):
            if not functional or request.evidence.test_dispute is not None:
                return RejectedReport("Test logic is only authorized for ordinary functional test design")
            try:
                return self.services.scaffold.assemble(request, response)
            except (EngineeringError, SyntaxError, UnicodeError) as error:
                return RejectedReport(str(error))
        if functional and isinstance(response, FileProposal):
            return RejectedReport("Return test bodies using the tests schema, not complete files")
        return response

    def validate(self, request: RoleRequest, response: RoleResponse) -> tuple[FailureKind, str] | None:
        if isinstance(response, RejectedReport):
            kind = (FailureKind.MECHANICAL if request.evidence.phase in ("test_functional", "oracle_review")
                    else FailureKind.REPORT)
            return kind, response.diagnostic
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
                    ("test_design", "test_functional", "test_refactor", "test_dispute_repair")):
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
