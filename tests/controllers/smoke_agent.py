import json

from hephaestus.data_classes.architecture.contract import Contract
from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.reports.architect_plan import ArchitectPlan
from hephaestus.data_classes.reports.behaviour import Behaviour
from hephaestus.data_classes.reports.behaviour_specification import BehaviourSpecification
from hephaestus.data_classes.reports.file_change import FileChange
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.enums.role import Role
from tests.controllers.scripted_agent import ScriptedAgent


class SmokeAgent:
    def __init__(self, semantic_fault: bool = False) -> None:
        self.semantic_fault = semantic_fault
        self.reviewer = ScriptedAgent()

    def execute(self, assignment: Assignment) -> RoleResponse:
        if assignment.role == Role.SPECIFICATOR:
            return BehaviourSpecification((
                Behaviour("BH-001", "ordinary text", "format", "Python lowercase result",
                          ("REQ-001", "REQ-004", "REQ-005")),
                Behaviour("BH-002", "empty string", "format", "empty string", ("REQ-004",)),
                Behaviour("BH-003", "Unicode text", "format", "Python lowercase result",
                          ("REQ-004", "REQ-005")),
                Behaviour("BH-004", "existing uppercase formatter", "format", "unchanged result",
                          ("REQ-005",)),
                Behaviour("BH-005", "either formatter", "render report", "substitution works",
                          ("REQ-003", "REQ-004", "REQ-006", "REQ-011")),
            ), ("REQ-003", "REQ-004", "REQ-006", "REQ-007", "REQ-008", "REQ-009", "REQ-010",
                "REQ-011", "REQ-013", "REQ-014", "REQ-015", "REQ-016"))
        if assignment.role == Role.ARCHITECT:
            manifest = json.loads((assignment.workspace / "architecture.json").read_text())
            manifest["bindings"].append({
                "implementation": "services.lower_formatter.LowerFormatter",
                "port": "interfaces.formatter.Formatter",
                "consumer_module": "services.report", "receiver": "self._formatter",
                "annotation_sites": ["services.report.Report.__init__.formatter"]})
            path = "src/demo/services/lower_formatter.py"
            contract = Contract(path, "LowerFormatter", "src/demo/interfaces/formatter.py", "Formatter",
                                "src/demo/services/report.py", "Report")
            assert "FIXED IMPLEMENTATION SCOPE" in assignment.prompt
            return ArchitectPlan("Reuse Formatter through Report", (contract,), (),
                                 ("Preserve UpperFormatter",), ("Lowercase substitution",),
                                 json.dumps(manifest), source_paths_omitted=True)
        if assignment.role == Role.TESTER and assignment.phase == "test_design":
            code = ("import importlib.util\n\n"
                    "from src.demo.services.report import Report\n"
                    "from src.demo.services.upper_formatter import UpperFormatter\n\n\n"
                    "class TestLowerFormatter:\n"
                    "    def test_substitution(self) -> None:\n"
                    "        assert importlib.util.find_spec('src.demo.services.lower_formatter') is not None\n"
                    "        from src.demo.services.lower_formatter import LowerFormatter\n\n"
                    "        assert Report(LowerFormatter()).render('HELLO') == 'hello'\n"
                    "        assert Report(LowerFormatter()).render('') == ''\n"
                    "        assert Report(LowerFormatter()).render('Ä') == 'ä'\n"
                    "        assert Report(UpperFormatter()).render('hello') == 'HELLO'\n")
            return FileProposal("Test polymorphic substitution", (
                FileChange("tests/services/test_lower_formatter.py", code),), "rationale")
        if assignment.role == Role.DEVELOPER:
            expression = 'value.lower().replace("ß", "ss")' if self.semantic_fault else "value.lower()"
            return FileProposal("Implement existing Formatter contract", (
                FileChange("src/demo/services/lower_formatter.py",
                           "class LowerFormatter:\n    def format(self, value: str) -> str:\n"
                           f"        return {expression}\n"),), "summary")
        return self.reviewer.execute(assignment)
