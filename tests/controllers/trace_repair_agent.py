import json
from dataclasses import replace

from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.reports.behaviour import Behaviour
from hephaestus.data_classes.reports.behaviour_specification import BehaviourSpecification
from hephaestus.data_classes.reports.behaviour_trace import BehaviourTrace
from hephaestus.data_classes.reports.file_change import FileChange
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.data_classes.reports.trace_correction import TraceCorrection
from tests.controllers.scripted_agent import ScriptedAgent
from tests.controllers.traced_fixture_agent import TracedFixtureAgent


class TraceRepairAgent:
    def __init__(self, mode: str) -> None:
        self.mode = mode
        self.original = TracedFixtureAgent(ScriptedAgent())
        self.attempts = 0

    def execute(self, assignment: Assignment) -> RoleResponse:
        response = self.original.execute(assignment)
        if isinstance(response, BehaviourSpecification):
            return replace(response, behaviours=tuple(
                Behaviour(f"BH-{i:03d}", "existing Value", f"scenario {i}", "value is 2", ("REQ-001",))
                for i in range(1, 12)))
        if assignment.phase != "test_design":
            return response
        assert isinstance(response, FileProposal)
        self.attempts += 1
        if self.attempts == 1:
            if self.mode == "unsolicited":
                return TraceCorrection(response.trace)
            files = (FileChange("tests/data_classes/test_old.py", "forbidden"),) if self.mode == "unauthorized" else response.files
            return replace(response, files=files, trace=response.trace[:9])
        raw, _ = json.JSONDecoder().raw_decode(assignment.prompt.split("Assignment evidence:\n", 1)[1])
        if self.mode == "unsolicited":
            assert not raw["missing_trace_ids"]
            return TraceCorrection(response.trace)
        assert raw["missing_trace_ids"] == ["BH-010", "BH-011"]
        assert [item["id"] for item in raw["rejected_report"]["trace"]] == [f"BH-{i:03d}" for i in range(1, 10)]
        assert not (assignment.workspace / "tests/data_classes/test_value.py").exists()
        if self.mode == "replacement":
            return replace(response, description="Complete corrected proposal")
        additions = {
            "missing": response.trace[-1:],
            "duplicate": (response.trace[-1], response.trace[-1]),
            "foreign": (response.trace[-1], BehaviourTrace("BH-999", "invalid")),
            "overwrite": (response.trace[-1], response.trace[0]),
            "blank": (response.trace[-1], BehaviourTrace("BH-010", " ")),
        }
        return TraceCorrection(additions.get(self.mode, response.trace[-2:]))
