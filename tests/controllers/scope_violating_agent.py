from dataclasses import replace

from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.reports.file_change import FileChange
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.enums.role import Role
from tests.controllers.scripted_agent import ScriptedAgent


class ScopeViolatingAgent(ScriptedAgent):
    def execute(self, assignment: Assignment) -> RoleResponse:
        report = super().execute(assignment)
        if assignment.role == Role.DEVELOPER:
            assert isinstance(report, FileProposal)
            report = replace(report, files=(FileChange("src/unapproved.py", "value = 2"),))
        return report
