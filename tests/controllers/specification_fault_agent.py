import json
from dataclasses import replace

from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.reports.architect_plan import ArchitectPlan
from hephaestus.data_classes.reports.behaviour import Behaviour
from hephaestus.data_classes.reports.behaviour_specification import BehaviourSpecification
from hephaestus.data_classes.reports.behaviour_trace import BehaviourTrace
from hephaestus.data_classes.reports.escalation import Escalation
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.data_classes.reports.test_assessment import TestAssessment as FunctionalAssessment
from hephaestus.enums.role import Role
from tests.controllers.recovery_agent import RecoveryAgent
from tests.controllers.scripted_agent import ScriptedAgent
from tests.controllers.traced_fixture_agent import TracedFixtureAgent


class SpecificationFaultAgent:
    def __init__(self, mode: str, phase: str = "specification") -> None:
        self.mode, self.phase = mode, phase
        self.original = TracedFixtureAgent(RecoveryAgent("proactive")
                                           if mode == "step_missing" else ScriptedAgent())
        self.attempts = 0

    def execute(self, assignment: Assignment) -> RoleResponse:
        if assignment.role == Role.SPECIFICATOR:
            return self._specify(assignment)
        response = self.original.execute(assignment)
        if assignment.phase != self.phase:
            return response
        self.attempts += 1
        if self.mode == "challenge":
            return Escalation("operator", "Specification omits requested behaviour")
        if self.mode == "corrected" and self.attempts > 1:
            assert "Missing behaviour evidence" in assignment.prompt
            return response
        assert isinstance(response, (ArchitectPlan, FileProposal, Review, FunctionalAssessment))
        if self.mode == "unknown":
            return replace(response, trace=(BehaviourTrace("BH-999", "unknown"),))
        if self.mode == "duplicate_trace":
            return replace(response, trace=(*response.trace, response.trace[0]))
        if self.mode == "step_missing":
            return replace(response, trace=response.trace[:1])
        return replace(response, trace=())

    def _specify(self, assignment: Assignment) -> RoleResponse:
        raw, _ = json.JSONDecoder().raw_decode(assignment.prompt.split("Assignment evidence:\n", 1)[1])
        assert raw["task"] == "new value"
        assert raw["specification"] is None
        first = Behaviour("BH-001", "existing Value", "read value", "value is 2", "new value")
        second = Behaviour("BH-002", "existing Value", "read value again", "value remains 2", "new value")
        spec = BehaviourSpecification((first, second), ())
        if self.phase != "specification":
            return spec
        self.attempts += 1
        if self.mode == "ambiguous":
            return Escalation("operator", "Which new value is requested?")
        if self.mode == "corrected":
            if self.attempts > 1:
                assert "ungrounded behaviour" in assignment.prompt
                return spec
            return replace(spec, behaviours=(replace(first, request_excerpt="fabricated"), second))
        if self.mode == "empty":
            return replace(spec, behaviours=())
        if self.mode == "duplicate":
            return replace(spec, behaviours=(first, first))
        if self.mode == "duplicate_behaviour":
            return replace(spec, behaviours=(first, replace(first, id="BH-002")))
        if self.mode == "fabricated_constraint":
            return replace(spec, constraints=("invented",))
        if self.mode == "blank":
            return replace(spec, behaviours=(replace(first, then=" "), second))
        if self.mode == "wrong_role":
            return FileProposal("unauthorized", (), "summary")
        return replace(spec, behaviours=(replace(first, request_excerpt="fabricated"), second))
