"""Role authority and review decisions over typed records."""

from .domain import EngineeringError, Role
from .policy import Policy
from .reports import (
    Advice, ArchitectPlan, Escalation, FileProposal, Review, ReviewCriteria,
    RoleResponse, TestAssessment,
)


class RoleReports:
    def __init__(self, criteria: ReviewCriteria) -> None:
        self.criteria = criteria

    def validate_report(self, role_phase: tuple[Role, str], response: RoleResponse) -> None:
        role, phase = role_phase
        valid = {
            Role.ARCHITECT: isinstance(response, ArchitectPlan),
            Role.TESTER: (isinstance(response, TestAssessment) if phase == "test_review"
                          else isinstance(response, FileProposal) and response.kind == "rationale"),
            Role.DEVELOPER: isinstance(response, FileProposal) and response.kind == "summary",
            Role.REVIEWER: isinstance(response, Review),
        }
        if not valid[role]:
            raise EngineeringError("Invalid " + role.value + " report schema")
        if isinstance(response, ArchitectPlan):
            if not response.source_paths or not response.invariants or not response.acceptance:
                raise EngineeringError("Invalid architect report schema")
        if isinstance(response, TestAssessment):
            if response.verdict not in ("pass", "fail") or (
                    response.verdict == "fail" and not response.findings):
                raise EngineeringError("Invalid tester report schema")
        if isinstance(response, Review):
            if (response.verdict not in ("approve", "reject")
                    or response.verdict == "reject" and not response.findings
                    or not self._evidence(response)):
                raise EngineeringError("Invalid reviewer report schema")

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


class RoleAuthority:
    def escalation(self, role: Role, response: RoleResponse) -> Escalation | None:
        if not isinstance(response, Escalation):
            return None
        routes = {
            Role.ARCHITECT: frozenset({"operator"}),
            Role.TESTER: frozenset({"architect", "operator"}),
            Role.DEVELOPER: frozenset({"architect", "tester", "reviewer", "operator"}),
            Role.REVIEWER: frozenset({"architect", "tester", "operator"}),
        }
        if response.target not in routes[role] or not response.reason.strip():
            raise EngineeringError("Unauthorized or malformed escalation from " + role.value)
        if response.legacy:
            label = {Role.ARCHITECT: "Architect did not produce design",
                     Role.DEVELOPER: "Developer reported a blocker"}.get(
                         role, role.value + " reported a blocker")
            return Escalation("operator", label + ": " + response.reason)
        return response

    def approved_scope(self, plan: ArchitectPlan, policy: Policy) -> tuple[str, ...]:
        scope: list[str] = []
        if not plan.source_paths:
            raise EngineeringError("Architect must identify exact approved source paths")
        for name in plan.source_paths:
            policy.safe_path(name)
            if (name in scope or any(char in name for char in "*?[]")
                    or not policy.matches(name, policy.source) or policy.matches(name, policy.tests)
                    or policy.is_protected(name)):
                raise EngineeringError("Architect source path outside operator authority: " + name)
            scope.append(name)
        return tuple(scope)

    def validate_source_proposal(self, response: RoleResponse, scope: tuple[str, ...]) -> None:
        if not isinstance(response, FileProposal) or not response.files:
            raise EngineeringError("Empty developer proposal")
        if any(item.path not in scope for item in response.files):
            raise EngineeringError("Developer proposal outside approved architectural scope")
