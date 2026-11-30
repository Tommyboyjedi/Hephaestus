from dataclasses import replace

from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.reports.intake_challenge import IntakeChallenge
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.data_classes.reports.source_citation import SourceCitation
from tests.controllers.smoke_agent import SmokeAgent


class IntakeChallengeAgent:
    def __init__(self, mode: str) -> None:
        self.mode = mode
        self.phases: list[str] = []
        self.original = SmokeAgent()

    def execute(self, assignment: Assignment) -> RoleResponse:
        phase = assignment.phase
        self.phases.append(phase)
        if phase == "intake_challenge":
            return self._challenge(assignment)
        report = self.original.execute(assignment)
        if phase != "intake_review":
            return report
        assert isinstance(report, Review)
        assert '"mechanical_intake_passed": true' in assignment.prompt
        assert "Repository access is via controller-supplied evidence" in assignment.prompt
        if self.phases.count(phase) > 1:
            assert "intake_challenge" in assignment.prompt
            if self.mode == "corrected":
                return report
        return replace(report, verdict="reject", findings=(
            "UpperFormatter must inherit Formatter",
            "Factory cannot construct DemoCommand",
            "DemoCommand is not registered",
            "ENG-022 missing binding",
        ), engineering_compliant=False)

    def _challenge(self, assignment: Assignment) -> IntakeChallenge:
        assert '"intake_rejection": {' in assignment.prompt
        assert "UpperFormatter must inherit Formatter" in assignment.prompt
        assert "INTAKE CHALLENGE ONLY" in assignment.prompt
        registry = SourceCitation("architecture.json",
            '"implementation": "entrypoints.demo_command.DemoCommand"')
        factory = SourceCitation("src/demo/factories/demo_factory.py",
            "command: CommandPort = DemoCommand(DemoFactory())")
        if self.mode == "bad_quote":
            factory = replace(factory, excerpt="fabricated excerpt")
        if self.mode == "bad_path":
            registry = replace(registry, path="../outside.json")
        assessment = "audit_discrepancy" if self.mode == "audit_discrepancy" else "disputed"
        return IntakeChallenge(assessment, "Structural typing and factory binding are valid; no duplication shown",
                               (registry, factory))
