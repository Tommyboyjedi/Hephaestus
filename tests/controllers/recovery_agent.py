from dataclasses import replace

from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.reports.architect_plan import ArchitectPlan
from hephaestus.data_classes.reports.behaviour_step import BehaviourStep
from hephaestus.data_classes.reports.file_change import FileChange
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.recovery_diagnosis import RecoveryDiagnosis
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.review_claim import ReviewClaim
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.enums.claim_kind import ClaimKind
from tests.controllers.scripted_agent import ScriptedAgent


class RecoveryAgent:
    def __init__(self, mode: str = "architect") -> None:
        self.mode = mode
        self.phases: list[str] = []
        self.original = ScriptedAgent()
        self.path = "src/demo/data_classes/value.py"

    def execute(self, assignment: Assignment) -> RoleResponse:
        phase = assignment.phase
        self.phases.append(phase)
        if phase == "recovery_diagnosis":
            assert "failures" in assignment.prompt
            owner = self.mode if self.mode in ("developer", "tester", "technical", "requester") else ("tester" if self.mode == "frozen" else "architect")
            return RecoveryDiagnosis(owner, "Repeated failure", ("implementation evidence",), "Split behaviour")
        if phase in ("design", "recovery_design"):
            plan = self._plan(phase)
            if phase == "recovery_design" and self.mode == "bound_recovery":
                assert "FIXED IMPLEMENTATION SCOPE" in assignment.prompt
                return replace(plan, source_paths=(), source_paths_omitted=True)
            return plan
        if phase in ("test_design", "recovery_test_design"):
            return self._tests(phase)
        if phase in ("implementation", "implementation_step"):
            return self._implementation(assignment)
        report = self.original.execute(assignment)
        if phase == "recovery_preflight" and self.mode == "preflight_veto":
            assert isinstance(report, Review)
            return replace(report, verdict="reject", findings=("Unsound recovery",), claims=(
                ReviewClaim("Unsound recovery", "S", ClaimKind.SEMANTIC, "Value",
                            "src/demo/data_classes/value.py", "class Value:"),))
        if phase == "final_review" and self.mode == "persistent":
            assert isinstance(report, Review)
            return replace(report, verdict="reject", findings=("Unresolved failure",), claims=(
                ReviewClaim("Unresolved failure", "S", ClaimKind.SEMANTIC, "Value",
                            "src/demo/data_classes/value.py", "class Value:"),))
        return report

    def _plan(self, phase: str) -> ArchitectPlan:
        scope = (self.path,)
        acceptance = ("value is 2 and label is ready",)
        steps: tuple[BehaviourStep, ...] = ()
        if phase == "recovery_design" or self.mode == "proactive":
            steps = (BehaviourStep("Set value", scope, ("value is 2",)),
                     BehaviourStep("Set label", scope, ("label is ready",)))
        if phase == "recovery_design" and self.mode == "scope":
            scope = (*scope, "src/demo/data_classes/other.py")
            steps = ()
        if phase == "recovery_design" and self.mode == "weaken":
            acceptance = ("value is 2",)
        return ArchitectPlan("Preserve Value; implement both behaviours", (), scope,
                             ("old tests intact",), acceptance, steps=steps)

    def _tests(self, phase: str) -> FileProposal:
        name = "tests/data_classes/test_value.py"
        if phase == "recovery_test_design" and self.mode != "frozen":
            return FileProposal("Supplement edge cases", (FileChange(
                "tests/data_classes/test_additional.py",
                "from src.demo.data_classes.value import Value\n\n\nclass TestAdditional:\n"
                "    def test_integer(self) -> None:\n        assert isinstance(Value().value, int)\n"),), "rationale")
        return FileProposal("Both original behaviours", (FileChange(name,
            "from src.demo.data_classes.value import Value\n\n\nclass TestValue:\n"
            "    def test_value(self) -> None:\n        assert Value().value == 2\n"
            "        assert getattr(Value(), 'label', '') == 'ready'\n"),), "rationale")

    def _implementation(self, assignment: Assignment) -> FileProposal:
        text = "from dataclasses import dataclass\n\n\n@dataclass(frozen=True)\nclass Value:\n"
        if assignment.phase == "implementation_step":
            second = '"completed_steps": [\n    "Set value"' in assignment.prompt
            if second:
                assert "value: int = 2" in (assignment.workspace / self.path).read_text()
            else:
                assert "value: int = 1" in (assignment.workspace / self.path).read_text()
            text += "    value: int = 2\n" + ("    label: str = 'ready'\n" if second else "")
            path = "src/demo/data_classes/other.py" if self.mode == "step_scope" else self.path
            return FileProposal("One bounded step", (FileChange(path, text),), "summary")
        if "recovery_diagnosis" in self.phases:
            text += "    value: int = 2\n    label: str = 'ready'\n"
            return FileProposal("Correct implementation", (FileChange(self.path, text),), "summary")
        # A persistent wrong implementation remains isolated from the original checkout.
        return FileProposal("Incorrect implementation", (FileChange(self.path,
            text + "    value: int = 3\n"),), "summary")
