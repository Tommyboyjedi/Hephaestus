from dataclasses import replace

from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.review_claim import ReviewClaim
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.enums.claim_kind import ClaimKind
from tests.controllers.scripted_agent import ScriptedAgent


class PreflightRejectingAgent(ScriptedAgent):
    def execute(self, assignment: Assignment) -> RoleResponse:
        report = super().execute(assignment)
        if assignment.phase == "preflight":
            assert "red_evidence" in assignment.prompt
            assert isinstance(report, Review)
            report = replace(report, verdict="reject", findings=("incorrect red test",), claims=(
                ReviewClaim("incorrect red test", "S", ClaimKind.SEMANTIC, "Value",
                            "src/demo/data_classes/value.py", "class Value:"),))
        return report
