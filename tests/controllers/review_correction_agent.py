from dataclasses import replace

from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.review_claim import ReviewClaim
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.enums.claim_kind import ClaimKind
from tests.controllers.scripted_agent import ScriptedAgent


class ReviewCorrectionAgent:
    def __init__(self, mode: str, phase: str = "intake_review") -> None:
        self.mode = mode
        self.phase = phase
        self.phases: list[str] = []
        self.original = ScriptedAgent()
        self.reports = 0

    def execute(self, assignment: Assignment) -> RoleResponse:
        self.phases.append(assignment.phase)
        report = self.original.execute(assignment)
        if assignment.phase != self.phase:
            return report
        assert isinstance(report, Review)
        self.reports += 1
        if self.reports > 1:
            assert "Contradictory reviewer approval" in assignment.prompt
            assert "independently re-inspect" in assignment.prompt
            if self.mode == "reject":
                return replace(report, verdict="reject", findings=("Actual deficiency",), claims=(
                ReviewClaim("Actual deficiency", "S", ClaimKind.SEMANTIC, "Value",
                            "src/demo/data_classes/value.py", "class Value:"),))
            if self.mode != "persistent":
                return report
        if self.mode == "false_check":
            return replace(report, engineering_compliant=False)
        return replace(report, findings=("Positive observation about a test",))
