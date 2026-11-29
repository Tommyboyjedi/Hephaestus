from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.reports.advice import Advice
from hephaestus.data_classes.reports.escalation import Escalation
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.enums.role import Role
from tests.controllers.scripted_agent import ScriptedAgent


class ConsultingAgent(ScriptedAgent):
    def __init__(self, scenario: str) -> None:
        super().__init__()
        self.scenario = scenario
        self.asked = False

    def execute(self, assignment: Assignment) -> RoleResponse:
        if assignment.phase == "consultation":
            self.calls.append(assignment.role)
            if self.scenario == "invalid_advice":
                return FileProposal("invalid advice", (), "summary")
            return Advice("reuse approved interface", self.scenario == "material_change")
        if assignment.role == Role.DEVELOPER and (
                not self.asked or self.scenario == "loop"):
            self.calls.append(assignment.role)
            self.asked = True
            return Escalation("architect", "which interface?")
        if assignment.role == Role.DEVELOPER:
            assert "reuse approved interface" in assignment.prompt
        return super().execute(assignment)
