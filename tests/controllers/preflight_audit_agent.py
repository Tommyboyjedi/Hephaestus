import json
from dataclasses import replace

from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.review_claim import ReviewClaim
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.enums.claim_kind import ClaimKind
from tests.controllers.scripted_agent import ScriptedAgent


class PreflightAuditAgent:
    def __init__(self, mode: str) -> None:
        self.mode = mode
        self.original = ScriptedAgent()
        self.preflights = 0

    def execute(self, assignment: Assignment) -> RoleResponse:
        response = self.original.execute(assignment)
        if assignment.phase != "preflight":
            return response
        self.preflights += 1
        raw, _ = json.JSONDecoder().raw_decode(assignment.prompt.split("Assignment evidence:\n", 1)[1])
        assert raw["red_gate"]["accepted"]
        assert raw["red_gate"]["assessment"]["code"] == 1
        assert "PREFLIGHT ONLY" in assignment.prompt
        if self.preflights > 1:
            assert "expected by policy" in raw["report_correction"]
            if self.mode == "corrected":
                return response
        assert isinstance(response, Review)
        subject = {"integrity": "red_gate_integrity", "semantic": "wrong expected value"}.get(
            self.mode, "red_exit_code")
        kind = ClaimKind.SEMANTIC if self.mode == "semantic" else ClaimKind.AUDIT_DISCREPANCY
        finding = "Incorrect test expectation" if self.mode == "semantic" else "Red verification discrepancy"
        claim = ReviewClaim(finding, "ENG-014", kind, subject, "@red", "0")
        return replace(response, verdict="reject", findings=(finding,), claims=(claim,))
