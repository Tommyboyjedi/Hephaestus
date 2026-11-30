from dataclasses import replace

from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.review_claim import ReviewClaim
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.enums.claim_kind import ClaimKind
from hephaestus.enums.role import Role
from tests.controllers.scripted_agent import ScriptedAgent


class RejectingAgent(ScriptedAgent):
    def execute(self, assignment: Assignment) -> RoleResponse:
        result = super().execute(assignment)
        if assignment.role == Role.REVIEWER and assignment.phase == "final_review":
            assert isinstance(result, Review)
            result = replace(result, verdict="reject", findings=("architectural regression",), claims=(
                ReviewClaim("architectural regression", "S", ClaimKind.SEMANTIC, "Value",
                            "src/demo/data_classes/value.py", "class Value:"),))
        return result
