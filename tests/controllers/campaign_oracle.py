import json

from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.reports.oracle_decision import OracleDecision
from hephaestus.data_classes.reports.test_assessment import TestAssessment


class CampaignOracle:
    def assess(self, assignment: Assignment, case: tuple[str, str, int]) -> TestAssessment | OracleDecision:
        mode, identifier, count = case
        raw, _ = json.JSONDecoder().raw_decode(assignment.prompt.split("Assignment evidence:\n", 1)[1])
        if assignment.phase == "oracle_dispute":
            if mode == "dispute_unsupported":
                return TestAssessment("fail", ("Wrong expected result",), "unsupported assertion")
            if mode == "test_dispute":
                selector = raw["disputed_selectors"][0]
                ref = raw["active_behaviour"]["request_refs"][0]
                return TestAssessment("fail", ("Wrong expected result",), selector + " " + ref)
        if assignment.phase == "oracle_dispute":
            return TestAssessment("pass", (), "Independent dispute checked")
        selector = raw["test_selectors"][0]
        facts = raw["oracle_facts"]
        assert facts["red_gate"]["accepted"] and facts["selected_test_source"][0][0] == selector
        assert facts["red_gate"]["assessment"]["structured"]
        if mode == "oracle_wire_exhausted" and identifier == "BH-001":
            return TestAssessment("fail", ("Legacy report schema",), "wrong wire contract")
        if mode == "refactored_oracle_veto" and identifier == "BH-001" and count == 2:
            assert raw["oracle_assessment"] is None
            return OracleDecision(False, True, True, selector + ": Refactored oracle rejected")
        if mode == "oracle_exhausted" and identifier == "BH-002":
            return OracleDecision(False, True, True, selector + ": Wrong expected result for empty input")
        if mode == "oracle_repair" and identifier == "BH-001" and count == 1:
            return OracleDecision(False, True, True, selector + ": Wrong expected result")
        return OracleDecision(True, True, True, selector + ": Independent oracle checked")
