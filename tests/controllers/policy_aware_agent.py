from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.reports.role_response import RoleResponse
from tests.controllers.scripted_agent import ScriptedAgent


class PolicyAwareAgent(ScriptedAgent):
    def execute(self, assignment: Assignment) -> RoleResponse:
        assert "project-specific invariant" in assignment.prompt
        assert "approved_project_policy" in assignment.prompt
        return super().execute(assignment)
