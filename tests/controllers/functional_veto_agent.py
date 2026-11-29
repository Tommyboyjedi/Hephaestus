from dataclasses import replace

from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.data_classes.reports.test_assessment import TestAssessment as FunctionalAssessment
from tests.controllers.scripted_agent import ScriptedAgent


class FunctionalVetoAgent(ScriptedAgent):
    def execute(self, assignment: Assignment) -> RoleResponse:
        report = super().execute(assignment)
        if assignment.phase == "test_review":
            assert "verification_logs" in assignment.prompt
            assert isinstance(report, FunctionalAssessment)
            report = replace(report, verdict="fail", findings=("unmet edge case",))
        if assignment.phase == "final_review":
            assert "unmet edge case" in assignment.prompt
        return report
