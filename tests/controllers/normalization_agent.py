import json
from dataclasses import replace

from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.reports.architect_plan import ArchitectPlan
from hephaestus.data_classes.reports.file_change import FileChange
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.review_claim import ReviewClaim
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.data_classes.reports.test_assessment import TestAssessment as FunctionalAssessment
from hephaestus.enums.claim_kind import ClaimKind
from hephaestus.enums.role import Role
from tests.controllers.scripted_agent import ScriptedAgent


class NormalizationAgent:
    def __init__(self, mode: str = "success") -> None:
        self.mode = mode
        self.phases: list[str] = []
        self.feature = ScriptedAgent()

    def execute(self, assignment: Assignment) -> RoleResponse:
        phase = assignment.phase
        self.phases.append(phase)
        if phase == "normalization_design":
            assert "No feature work" in assignment.prompt
            assert '"task": "new value"' not in assignment.prompt
            scope = ("src/demo/legacy.py", "src/demo/data_classes/value.py",
                     "tests/test_old.py", "tests/data_classes/test_old.py")
            if self.mode == "protected":
                scope = (*scope, "conftest.py")
            return ArchitectPlan("Preserve Value and move existing test", (), scope,
                                 ("same Value", "same assertion"), ("all rules", "green tests"),
                                 json.dumps({"bindings": [], "exceptions": [{
                                     "name": "data_classes.value.Value", "reason": "Immutable test value",
                                     "methods": []}]}))
        if phase == "normalization_tests":
            text = ("from src.demo.data_classes.value import Value\n\n\nclass TestOld:\n"
                    "    def test_existing(self) -> None:\n"
                    "        assert isinstance(Value().value, int)\n")
            return FileProposal("preserve original test assertion", (
                FileChange("tests/test_old.py", None),
                FileChange("tests/data_classes/test_old.py", text)), "rationale")
        if phase == "normalization_implementation":
            text = (assignment.workspace / "src/demo/legacy.py").read_text()
            changes = (FileChange("src/demo/data_classes/value.py", text),)
            if self.mode != "leave_legacy":
                changes = (*changes, FileChange("src/demo/legacy.py", None))
            if self.mode == "cross_role":
                changes = (*changes, FileChange("tests/data_classes/test_old.py", "pass"))
            return FileProposal("move value without behaviour change", changes, "summary")
        if phase == "normalization_test_review":
            if self.mode == "tester_veto":
                return FunctionalAssessment("fail", ("test preservation not established",), "original tests")
            return FunctionalAssessment("pass", (), "preserved test assertion")
        report = self.feature.execute(assignment)
        if self.mode == "reviewer_veto" and phase == "normalization_final_review":
            assert isinstance(report, Review)
            return replace(report, verdict="reject", findings=("migration regression",), claims=(
                ReviewClaim("migration regression", "S", ClaimKind.SEMANTIC, "Value",
                            "src/demo/data_classes/value.py", "class Value:"),))
        if self.mode == "intake_veto" and phase == "intake_review":
            assert isinstance(report, Review)
            return replace(report, verdict="reject", findings=("semantic contract missing",), claims=(
                ReviewClaim("semantic contract missing", "S", ClaimKind.SEMANTIC, "Value",
                            "src/demo/data_classes/value.py", "class Value:"),))
        if assignment.role == Role.ARCHITECT and phase == "design":
            assert "value: int = 1" in (assignment.workspace / "src/demo/data_classes/value.py").read_text()
            assert not (assignment.workspace / "src/demo/legacy.py").exists()
        return report
