from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.reports.escalation import Escalation
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.enums.role import Role
from tests.controllers.scripted_agent import ScriptedAgent


class FailureAgent(ScriptedAgent):
    def __init__(self, fail_at: Role) -> None:
        super().__init__()
        self.fail_at = fail_at

    def execute(self, assignment: Assignment) -> RoleResponse:
        if assignment.role == self.fail_at:
            self.calls.append(assignment.role)
            return Escalation("operator", "unresolved requirement", True)
        return super().execute(assignment)
