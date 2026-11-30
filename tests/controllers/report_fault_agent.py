from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.reports.escalation import Escalation
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.enums.role import Role
from tests.controllers.scripted_agent import ScriptedAgent


class ReportFaultAgent:
    def __init__(self, target: Role, persistent: bool = False) -> None:
        self.target = target
        self.persistent = persistent
        self.original = ScriptedAgent()
        self.attempts = 0
        self.phases: list[str] = []

    def execute(self, assignment: Assignment) -> RoleResponse:
        self.phases.append(assignment.phase)
        if assignment.role != self.target:
            return self.original.execute(assignment)
        self.attempts += 1
        if self.attempts > 1 and not self.persistent:
            assert "report_correction" in assignment.prompt
            return self.original.execute(assignment)
        return Escalation("developer", "unauthorized transfer")
