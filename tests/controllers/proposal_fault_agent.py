from dataclasses import replace

from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.reports.architect_plan import ArchitectPlan
from hephaestus.data_classes.reports.file_change import FileChange
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.role_response import RoleResponse
from tests.controllers.scripted_agent import ScriptedAgent


class ProposalFaultAgent:
    def __init__(self, phase: str, persistent: bool = False) -> None:
        self.phase = phase
        self.persistent = persistent
        self.original = ScriptedAgent()
        self.attempts = 0

    def execute(self, assignment: Assignment) -> RoleResponse:
        response = self.original.execute(assignment)
        if assignment.phase != self.phase:
            return response
        self.attempts += 1
        if self.attempts > 1 and not self.persistent:
            return response
        if isinstance(response, ArchitectPlan):
            return replace(response, source_paths=("tests/data_classes/test_old.py",))
        assert isinstance(response, FileProposal)
        return replace(response, files=(FileChange("tests/data_classes/test_old.py", "pass"),))
