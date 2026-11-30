from hephaestus.configuration.review_criteria import ReviewCriteria
from hephaestus.data_classes.reports.advice import Advice
from hephaestus.data_classes.reports.architect_plan import ArchitectPlan
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.intake_challenge import IntakeChallenge
from hephaestus.data_classes.reports.recovery_diagnosis import RecoveryDiagnosis
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.data_classes.reports.test_assessment import TestAssessment
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError


class RoleReports:
    def __init__(self, criteria: ReviewCriteria) -> None:
        self.criteria = criteria

    def validate_report(self, role_phase: tuple[Role, str], response: RoleResponse) -> None:
        role, phase = role_phase
        if role == Role.ARCHITECT and phase == "intake_challenge":
            if (not isinstance(response, IntakeChallenge)
                    or response.assessment not in ("corroborated", "disputed", "audit_discrepancy")
                    or not response.reason.strip() or not response.citations
                    or any(not item.path.strip() or not item.excerpt.strip() for item in response.citations)):
                raise EngineeringError("Invalid independent intake challenge")
            return
        if role == Role.REVIEWER and phase == "recovery_diagnosis":
            if (not isinstance(response, RecoveryDiagnosis) or response.owner not in
                    ("developer", "architect", "tester", "technical", "requester")
                    or not response.reason.strip() or not response.evidence
                    or not response.recommendation.strip()):
                raise EngineeringError("Invalid recovery diagnosis")
            return
        valid = {
            Role.ARCHITECT: isinstance(response, ArchitectPlan),
            Role.TESTER: (isinstance(response, TestAssessment) if phase in ("test_review", "normalization_test_review")
                          else isinstance(response, FileProposal) and response.kind == "rationale"),
            Role.DEVELOPER: isinstance(response, FileProposal) and response.kind == "summary",
            Role.REVIEWER: isinstance(response, Review),
        }
        if not valid[role]:
            raise EngineeringError("Invalid " + role.value + " report schema")
        if isinstance(response, ArchitectPlan) and (
                not response.source_paths or not response.invariants or not response.acceptance):
            raise EngineeringError("Invalid architect report schema")
        if isinstance(response, TestAssessment) and (response.verdict not in ("pass", "fail")
                or response.verdict == "fail" and not response.findings):
            raise EngineeringError("Invalid tester report schema")
        if isinstance(response, Review):
            if response.verdict == "approve" and response.findings:
                raise EngineeringError("Contradictory reviewer approval: findings must be empty")
            if response.verdict not in ("approve", "reject") or (response.verdict == "reject"
                    and not any(item.strip() for item in response.findings)) or not self._evidence(response):
                raise EngineeringError("Invalid reviewer report schema: verdict, findings or evidence")
            if response.verdict == "approve" and not self.review_approved(response):
                raise EngineeringError("Contradictory reviewer approval: all required checks must be true")

    def validate_advice(self, response: RoleResponse) -> Advice:
        if not isinstance(response, Advice) or not response.advice.strip():
            raise EngineeringError("Invalid consultation response")
        return response

    def test_approved(self, response: RoleResponse) -> bool:
        return (isinstance(response, TestAssessment) and response.verdict == "pass"
                and not response.findings and bool(response.evidence.strip()))

    def review_approved(self, review: RoleResponse) -> bool:
        return (isinstance(review, Review) and review.verdict == "approve" and not review.findings
                and review.solid.passed and review.polymorphism and review.test_adequacy
                and review.engineering_compliant and self._evidence(review))

    def _evidence(self, review: Review) -> bool:
        return (len(review.evidence) == len(self.criteria.names)
                and {item.criterion for item in review.evidence} == self.criteria.names
                and all(item.detail.strip() for item in review.evidence))
