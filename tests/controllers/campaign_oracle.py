import json

from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.reports.test_assessment import TestAssessment


class CampaignOracle:
    def assess(self, assignment: Assignment, case: tuple[str, str, int]) -> TestAssessment:
        mode, identifier, count = case
        raw, _ = json.JSONDecoder().raw_decode(assignment.prompt.split("Assignment evidence:\n", 1)[1])
        if assignment.phase == "oracle_dispute":
            if mode == "dispute_unsupported":
                return TestAssessment("fail", ("Wrong expected result",), "unsupported assertion")
            if mode == "test_dispute":
                selector = raw["disputed_selectors"][0]
                ref = raw["active_behaviour"]["request_refs"][0]
                return TestAssessment("fail", ("Wrong expected result",), selector + " " + ref)
        if mode == "refactored_oracle_veto" and identifier == "BH-001" and count == 2:
            assert raw["oracle_assessment"] is None
            return TestAssessment("fail", ("Refactored oracle rejected",), "actual refactored test")
        if mode in ("recovery", "parent_veto") and identifier == "BH-002":
            return TestAssessment("fail", ("Wrong expected result for empty input",), "actual assertion")
        if mode == "oracle_repair" and identifier == "BH-001" and count == 1:
            return TestAssessment("fail", ("Wrong expected result",), "actual assertion")
        return TestAssessment("pass", (), "Independent oracle checked")
