from dataclasses import replace

from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.review_claim import ReviewClaim
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.enums.claim_kind import ClaimKind
from tests.controllers.scripted_agent import ScriptedAgent


class ReviewFactFaultAgent:
    def __init__(self, kind: ClaimKind, persistent: bool = False) -> None:
        self.kind = kind
        self.persistent = persistent
        self.original = ScriptedAgent()
        self.intakes = 0

    def execute(self, assignment: Assignment) -> RoleResponse:
        report = self.original.execute(assignment)
        if assignment.phase != "intake_review":
            return report
        self.intakes += 1
        if self.intakes > 1 and not self.persistent:
            assert "report_correction" in assignment.prompt
            return report
        assert isinstance(report, Review)
        claim = ReviewClaim("Injected finding", "ENG-003", self.kind,
                            "src/demo/data_classes/value.py", "src/demo/data_classes/value.py",
                            "class Value:")
        return replace(report, verdict="reject", findings=(claim.finding,), claims=(claim,))
