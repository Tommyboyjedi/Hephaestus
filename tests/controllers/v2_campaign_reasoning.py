import json

from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind


class V2CampaignReasoning:
    def __init__(self, mode: str) -> None:
        self.mode = mode
        self.calls: list[V2Commission] = []

    def reply(self, commission: V2Commission) -> str:
        self.calls.append(commission)
        kind = commission.kind
        if kind == V2ReasoningKind.SPECIFICATION:
            return json.dumps({"behaviours": [
                {"given": "Unicode uppercase", "when": "Format", "then": "Lowercase",
                 "requirements": ["REQ-001"]},
                {"given": "Mixed case words", "when": "Format", "then": "Title case",
                 "requirements": ["REQ-002"]}],
                "constraints": ["REQ-001", "REQ-002"], "context": []})
        if kind == V2ReasoningKind.SPECIFICATION_REVIEW:
            return json.dumps({"complete": True, "faithful": True, "minimal": True, "reason": "Task covered"})
        if kind == V2ReasoningKind.CAMPAIGN_REVIEW:
            return json.dumps({"requirements_complete": self.mode != "global_veto",
                               "constraints_preserved": True, "integration_correct": True,
                               "reason": "Independent whole-task review"})
        assert commission.behaviour is not None
        first = commission.behaviour.id == "BH-001"
        name = "LowerFormatter" if first else "TitleFormatter"
        if kind == V2ReasoningKind.DESIGN:
            return json.dumps({"existing_implementation": "services.upper_formatter.UpperFormatter",
                               "class_name": name})
        if kind == V2ReasoningKind.TESTS:
            catalog = json.loads(dict(commission.facts)["approved_symbols"])
            symbol = next(item["id"] for item in catalog if item["name"] == name)
            return json.dumps({"scenarios": [{"mode": "call", "description": "Formatter result",
                "symbol_id": symbol, "method": "format", "arguments": ["ÜBER" if first else "hELLO wORLD"],
                "expected": "über" if first else "Hello World", "constructor": []}]})
        if kind == V2ReasoningKind.IMPLEMENTATION:
            body = "return value.lower()" if first else "return value.title()"
            return json.dumps({"methods": [{"method": "format", "body": body}]})
        if kind == V2ReasoningKind.ORACLE:
            return json.dumps({"correct_expectations": True, "relevant_to_behaviour": True,
                               "can_execute_after_implementation": True, "reason": "Correct expectation"})
        assert kind == V2ReasoningKind.FINAL_REVIEW
        return json.dumps({"correct_behaviour": first or self.mode != "second_veto",
                           "preserves_contracts": True, "tests_adequate": True,
                           "reason": "Independent package review"})
