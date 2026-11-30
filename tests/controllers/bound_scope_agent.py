import json

from hephaestus.adapters.payload_parser import PayloadParser
from hephaestus.adapters.report_codec import ReportCodec
from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.reports.role_response import RoleResponse
from tests.controllers.scripted_agent import ScriptedAgent


class BoundScopeAgent:
    def __init__(self, mode: str) -> None:
        self.mode = mode
        self.original = ScriptedAgent()
        self.designs = 0

    def execute(self, assignment: Assignment) -> RoleResponse:
        if assignment.phase != "design":
            return self.original.execute(assignment)
        self.designs += 1
        raw = {"design": "return 2", "contracts": [],
               "invariants": ["old tests intact"], "acceptance": ["value is 2"]}
        if self.mode == "explicit":
            raw["source_paths"] = ["src/demo/data_classes/value.py"]
        if self.mode == "empty":
            raw["source_paths"] = []
        if self.mode == "unauthorized" or self.mode == "corrected" and self.designs == 1:
            raw["source_paths"] = ["src/demo/data_classes/value.py", "tests/data_classes/test_value.py"]
        if self.mode == "corrected" and self.designs == 2:
            assert "Architect source path outside operator authority" in assignment.prompt
            assert "FIXED IMPLEMENTATION SCOPE" in assignment.prompt
        return ReportCodec(PayloadParser()).decode(json.dumps(raw))
