import json

from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.reports.behaviour import Behaviour
from hephaestus.data_classes.reports.behaviour_specification import BehaviourSpecification
from hephaestus.data_classes.reports.behaviour_trace import BehaviourTrace
from hephaestus.data_classes.reports.file_change import FileChange
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.enums.role import Role


class FocusedSubdivisionAgent:
    def __init__(self, mode: str = "split") -> None:
        self.mode = mode
        self.calls: list[tuple[Role, str]] = []
        self.attempts: dict[str, int] = {}
        self.splits = 0

    def execute(self, assignment: Assignment) -> RoleResponse:
        raw, _ = json.JSONDecoder().raw_decode(assignment.prompt.split("Assignment evidence:\n", 1)[1])
        focus = raw["active_behaviour"]
        self.calls.append((assignment.role, focus["id"]))
        if assignment.phase == "behaviour_split":
            self.splits += 1
            failure = raw["subdivision_failure"]
            assert failure["correction"] == 1
            assert failure["kind"] == ("authority" if self.mode == "authority" else "invalid_report")
            assert "specification" not in raw and "behaviour_tree" not in raw and "task" not in raw
            assert [span["id"] for span in raw["parent_request_spans"]] == ["REQ-001"]
            assert [span["id"] for span in raw["inherited_constraints"]] == ["REQ-003"]
            assert "existing behaviour preserved" not in assignment.prompt
            if self.mode == "foreign_split" and self.splits == 2:
                assert "allowed: REQ-001; foreign: REQ-002; missing: " in raw["report_correction"]
            parent = Behaviour(focus["id"], focus["given"], focus["when"], focus["then"],
                               tuple(focus["request_refs"]))
            return self._split(parent)
        assert assignment.role == Role.TESTER
        assert "FOCUSED COMMISSION" in assignment.prompt
        assert focus["id"] in assignment.prompt
        self.attempts[focus["id"]] = self.attempts.get(focus["id"], 0) + 1
        if self.attempts[focus["id"]] == 2:
            assert raw["report_correction"]
        corrected = self.mode == "corrected" and self.attempts[focus["id"]] == 2
        trace = (BehaviourTrace(focus["id"], "test_value"),) if corrected or self.mode == "authority" else ()
        path = "tests/data_classes/test_old.py" if self.mode == "authority" else "tests/data_classes/test_value.py"
        return FileProposal("focused test", (FileChange(path, "class TestValue:\n    def test_value(self) -> None:\n        assert False\n"),),
                            "rationale", trace=trace)

    def _split(self, focus: Behaviour) -> BehaviourSpecification:
        refs = focus.request_refs
        first = Behaviour("BH-001", focus.given, focus.when + " part one", focus.then, refs)
        second = Behaviour("BH-002", focus.given, focus.when + " part two", focus.then, refs)
        if self.mode == "bad_split" or (self.mode == "corrected_split" and self.splits == 1):
            second = Behaviour("BH-002", first.given, first.when, first.then, refs)
        if self.mode == "foreign_persistent" or (self.mode == "foreign_split" and self.splits == 1):
            second = Behaviour("BH-002", second.given, second.when, second.then, (*refs, "REQ-002"))
        return BehaviourSpecification((first, second), ())
