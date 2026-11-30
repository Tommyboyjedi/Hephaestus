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
from hephaestus.data_classes.reports.trace_correction import TraceCorrection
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
        if self.mode == "trace_patch":
            if self.attempts > 1:
                raw, _ = json.JSONDecoder().raw_decode(assignment.prompt.split("Assignment evidence:\n", 1)[1])
                assert raw["missing_trace_ids"] == ["BH-002"]
                assert raw["rejected_report"]["trace"][0]["id"] == "BH-001"
                assert "TRACE-ONLY CORRECTION" in assignment.prompt
                return TraceCorrection((response.trace[1],))
            return replace(response, trace=response.trace[:1])
        if self.mode == "unknown":
            return replace(response, trace=(BehaviourTrace("BH-999", "unknown"),))
        if self.mode == "duplicate_trace":
            return replace(response, trace=(*response.trace, response.trace[0]))
        if self.mode == "step_missing":
            return replace(response, trace=response.trace[:1])
        return replace(response, trace=())

    def _specify(self, assignment: Assignment) -> RoleResponse:
        raw, _ = json.JSONDecoder().raw_decode(assignment.prompt.split("Assignment evidence:\n", 1)[1])
        assert raw["task"] in ("new value", "new value\nDo not change existing tests.\n")
        assert raw["specification"] is None
        first = Behaviour("BH-001", "existing Value", "read value", "value is 2", ("REQ-001",))
        second = Behaviour("BH-002", "existing Value", "read value again", "value remains 2", ("REQ-001",))
        spec = BehaviourSpecification((first, second), ("REQ-002",) if len(raw["request_index"]) == 2 else ())
        if self.phase != "specification":
            return spec
        self.attempts += 1
        if self.mode == "ambiguous":
            return Escalation("operator", "Which new value is requested?")
        if self.mode == "corrected":
            if self.attempts > 1:
                assert "unknown request references" in assignment.prompt
                return spec
            return replace(spec, behaviours=(replace(first, request_refs=("REQ-999",)), second))
        if self.mode == "uncovered":
            return replace(spec, constraint_refs=())
        if self.mode == "multi_corrected":
            if self.attempts > 1:
                assert all(message in assignment.prompt for message in (
                    "BH-001: unknown request references", "BH-002: duplicate request references",
                    "constraint_refs: unknown request references", "Unaccounted request spans: REQ-002"))
                return spec
            return replace(spec, behaviours=(replace(first, request_refs=("REQ-999",)),
                           replace(second, request_refs=("REQ-001", "REQ-001"))),
                           constraint_refs=("REQ-998",))
        if self.mode == "missing_refs":
            return replace(spec, behaviours=(replace(first, request_refs=()), second))
        if self.mode == "duplicate_constraint":
            return replace(spec, constraint_refs=("REQ-001", "REQ-001"))
        if self.mode == "empty":
            return replace(spec, behaviours=())
        if self.mode == "duplicate":
            return replace(spec, behaviours=(first, first))
        if self.mode == "duplicate_behaviour":
            return replace(spec, behaviours=(first, replace(first, id="BH-002")))
        if self.mode == "fabricated_constraint":
            return replace(spec, constraint_refs=("REQ-999",))
        if self.mode == "blank":
            return replace(spec, behaviours=(replace(first, then=" "), second))
        if self.mode == "wrong_role":
            return FileProposal("unauthorized", (), "summary")
        return replace(spec, behaviours=(replace(first, request_refs=("REQ-999",)), second))
