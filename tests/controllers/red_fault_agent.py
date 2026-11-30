from dataclasses import replace

from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.reports.file_change import FileChange
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.role_response import RoleResponse
from tests.controllers.scripted_agent import ScriptedAgent


class RedFaultAgent:
    def __init__(self, mode: str, persistent: bool = False) -> None:
        self.mode = mode
        self.persistent = persistent
        self.original = ScriptedAgent()
        self.attempts = 0

    def execute(self, assignment: Assignment) -> RoleResponse:
        response = self.original.execute(assignment)
        if assignment.phase != "test_design":
            return response
        assert isinstance(response, FileProposal)
        self.attempts += 1
        if self.attempts > 1:
            assert not (assignment.workspace / "tests/data_classes/test_value.py").exists()
            assert "Rejected provisional tests" in assignment.prompt
            assert "rejected_tests" in assignment.prompt
            if not self.persistent:
                return response
        code = response.files[0].content
        assert code is not None
        suffixes = {
            "import": ("\n    def test_import(self) -> None:\n"
                       "        from src.demo.data_classes.absent import Missing\n"
                       "        assert Missing() is not None\n"),
            "exception": "\n    def test_exception(self) -> None:\n        raise ValueError('bad setup')\n",
        }
        if self.mode == "collection":
            code = "from src.demo.data_classes.absent import Missing\n" + code
        elif self.mode == "green":
            code = code.replace("== 2", "== 1")
        else:
            code += suffixes[self.mode]
        return replace(response, files=(FileChange(response.files[0].path, code),))
