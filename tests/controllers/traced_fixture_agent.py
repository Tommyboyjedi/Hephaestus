"""Adapt scripted regression fixtures to the explicit five-role report contract."""

import json
from dataclasses import replace

from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.reports.architect_plan import ArchitectPlan
from hephaestus.data_classes.reports.behaviour_trace import BehaviourTrace
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.data_classes.reports.test_assessment import TestAssessment as FunctionalAssessment
from hephaestus.interfaces.engineering.agent import Agent


class TracedFixtureAgent:
    def __init__(self, agent: Agent) -> None:
        self.agent = agent

    def execute(self, assignment: Assignment) -> RoleResponse:
        response = self.agent.execute(assignment)
        if not isinstance(response, (ArchitectPlan, FileProposal, Review, FunctionalAssessment)):
            return response
        raw, _ = json.JSONDecoder().raw_decode(assignment.prompt.split("Assignment evidence:\n", 1)[1])
        specification = raw["specification"]
        if specification is None:
            return response
        trace = tuple(BehaviourTrace(item["id"], "scripted fixture " + assignment.phase)
                      for item in specification["behaviours"])
        return replace(response, trace=trace)
