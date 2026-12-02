import json

from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from tests.controllers.v2_specification_fixture import V2SpecificationFixture


class V2SmokeReasoning:
    def __init__(self, mode: str) -> None:
        self.mode = mode

    def reply(self, commission: V2Commission) -> str:
        kind = commission.kind
        if kind in (V2ReasoningKind.SPECIFICATION, V2ReasoningKind.SPECIFICATION_REVIEW):
            return V2SpecificationFixture().reply(commission)
        if kind == V2ReasoningKind.DESIGN:
            return json.dumps({"existing_implementation": "services.upper_formatter.UpperFormatter",
                               "class_name": "LowerFormatter"})
        if kind == V2ReasoningKind.TESTS:
            return self._tests(commission)
        if kind == V2ReasoningKind.IMPLEMENTATION:
            return json.dumps({"methods": [{"method": "format", "body": "return value.lower()"}]})
        if kind == V2ReasoningKind.ORACLE:
            return json.dumps({"correct_expectations": True, "relevant_to_behaviour": True,
                               "can_execute_after_implementation": True, "reason": "Correct expectation"})
        if kind == V2ReasoningKind.FINAL_REVIEW:
            return json.dumps({"correct_behaviour": True, "preserves_contracts": True,
                               "tests_adequate": True, "reason": "Independent fixture review"})
        assert kind == V2ReasoningKind.CAMPAIGN_REVIEW
        evidence = json.loads(dict(commission.facts)["obligation_evidence"])
        obligations = [{"id": item["id"], "satisfied": True,
                        "evidence": [item["available_evidence"][0]], "reason": "Independent obligation assessment"}
                       for item in evidence]
        return json.dumps({"requirements_complete": self.mode != "smoke_veto",
                           "constraints_preserved": True, "integration_correct": True,
                           "reason": "Independent global fixture review", "obligations": obligations})

    def _tests(self, commission: V2Commission) -> str:
        assert commission.behaviour is not None
        catalog = json.loads(dict(commission.facts)["approved_symbols"])
        ids = {item["name"]: item["id"] for item in catalog}
        identifier = commission.behaviour.id
        if identifier == "BH-003":
            return json.dumps({"scenarios": [{"mode": "logic", "description": "Report substitution",
                "symbols": [ids[name] for name in ("Report", "LowerFormatter", "UpperFormatter")],
                "body": ("assert Report(LowerFormatter()).render('HELLO') == 'hello'\n"
                         "assert Report(UpperFormatter()).render('hello') == 'HELLO'")}]})
        assert identifier in ("BH-001", "BH-002")
        cases = (("ÜBER", "über"), ("HeLLo", "hello")) if identifier == "BH-001" else (("", ""),)
        return json.dumps({"scenarios": [{"mode": "call", "description": "Lowercase result",
            "symbol_id": ids["LowerFormatter"], "method": "format", "arguments": [value],
            "expected": expected, "constructor": []} for value, expected in cases]})
