from dataclasses import replace

from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.role_response import RoleResponse
from tests.controllers.scripted_agent import ScriptedAgent


class EngineeringVetoAgent(ScriptedAgent):
    def execute(self, assignment: Assignment) -> RoleResponse:
        report = super().execute(assignment)
        if assignment.phase == "final_review":
            assert isinstance(report, Review)
            report = replace(report, engineering_compliant=False)
        return report
