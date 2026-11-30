from hephaestus.configuration.review_criteria import ReviewCriteria
from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.reports.architect_plan import ArchitectPlan
from hephaestus.data_classes.reports.behaviour import Behaviour
from hephaestus.data_classes.reports.behaviour_specification import BehaviourSpecification
from hephaestus.data_classes.reports.evidence_item import EvidenceItem
from hephaestus.data_classes.reports.file_change import FileChange
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.recovery_diagnosis import RecoveryDiagnosis
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.data_classes.reports.solid_assessment import SolidAssessment
from hephaestus.data_classes.reports.test_assessment import TestAssessment as FunctionalAssessment
from hephaestus.enums.role import Role


class ScriptedAgent:
    def __init__(self, bad: bool = False) -> None:
        self.calls: list[Role] = []
        self.bad = bad
        self.review_prompt = ""

    def execute(self, assignment: Assignment) -> RoleResponse:
        self.calls.append(assignment.role)
        if assignment.role == Role.SPECIFICATOR:
            return BehaviourSpecification((Behaviour("BH-001", "existing Value", "read value",
                                                     "value is 2", ("REQ-001",)),), ())
        if assignment.phase == "recovery_diagnosis":
            reason = ("New tests did not produce expected red result"
                      if "New tests did not produce expected red result" in assignment.prompt
                      else "Correction budget exhausted")
            return RecoveryDiagnosis("requester", reason, ("Recorded failure evidence",),
                                     "Review original failure evidence")
        if assignment.role == Role.ARCHITECT:
            return ArchitectPlan("return 2", (), ("src/demo/data_classes/value.py",),
                                 ("old tests intact",), ("value is 2",))
        if assignment.role == Role.TESTER:
            if assignment.phase == "test_review":
                return FunctionalAssessment("pass", (), "test_value")
            return FileProposal("new behaviour", (FileChange("tests/data_classes/test_value.py",
                "from src.demo.data_classes.value import Value\n\n\nclass TestValue:\n"
                "    def test_value(self) -> None:\n"
                "        assert Value().value == 2\n"),),
                "rationale")
        if assignment.role == Role.DEVELOPER:
            return FileProposal("set value", (FileChange(
                "tests/data_classes/test_old.py" if self.bad else "src/demo/data_classes/value.py",
                "from dataclasses import dataclass\n\n\n@dataclass(frozen=True)\n"
                "class Value:\n    value: int = 2\n"),), "summary")
        self.review_prompt = assignment.prompt
        return Review("approve", (), SolidAssessment(True, True, True, True, True),
                      True, True, True, tuple(EvidenceItem(name, "fixture evidence")
                                             for name in sorted(ReviewCriteria().names)))
