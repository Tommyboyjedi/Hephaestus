from dataclasses import replace

from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.reports.intake_challenge import IntakeChallenge
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.data_classes.reports.source_citation import SourceCitation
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
        if assignment.phase == "intake_challenge":
            return IntakeChallenge("corroborated", "Fixture semantic veto is supported", (
                SourceCitation("src/demo/data_classes/value.py", "value: int = 1"),))
        report = self.original.execute(assignment)
        if assignment.phase != self.phase:
            return report
        assert isinstance(report, Review)
        self.reports += 1
        if self.reports > 1:
            assert "Contradictory reviewer approval" in assignment.prompt
            assert "independently re-inspect" in assignment.prompt
            if self.mode == "reject":
                return replace(report, verdict="reject", findings=("Actual deficiency",))
            if self.mode != "persistent":
                return report
        if self.mode == "false_check":
            return replace(report, engineering_compliant=False)
        return replace(report, findings=("Positive observation about a test",))
