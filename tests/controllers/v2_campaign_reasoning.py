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
            return self._specification(commission)
        if kind == V2ReasoningKind.SPECIFICATION_REVIEW:
            return json.dumps({"complete": True, "faithful": True, "minimal": True, "reason": "Task covered"})
        if kind == V2ReasoningKind.CAMPAIGN_REVIEW:
            return self._review(commission)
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

    def _specification(self, commission: V2Commission) -> str:
        constraints = [
            {"kind": "architecture", "requirement": "REQ-001", "excerpt": "Add LowerFormatter implementing Formatter"},
            {"kind": "architecture", "requirement": "REQ-002", "excerpt": "Add TitleFormatter implementing Formatter"},
            {"kind": "preservation", "requirement": "REQ-002", "excerpt": "Retain the original interfaces, registry entries and tests."},
        ]
        composition = "Compose TitleFormatter with a new CaseNormalizer Protocol and constructor-injected TitleNormalizer service."
        if composition in dict(commission.facts).get("original_task", ""):
            constraints.append({"kind": "architecture", "requirement": "REQ-002", "excerpt": composition})
        return json.dumps({"behaviours": [
            {"given": "Unicode uppercase", "when": "Format", "then": "Lowercase",
             "requirements": [{"requirement": "REQ-001", "excerpt": "uppercase Unicode becomes lowercase."}]},
            {"given": "Mixed case words", "when": "Format", "then": "Title case",
             "requirements": [{"requirement": "REQ-002", "excerpt": "mixed case words become title case."}]}],
            "constraints": constraints, "context": []})

    def _review(self, commission: V2Commission) -> str:
        evidence = json.loads(dict(commission.facts)["obligation_evidence"])
        obligations = [{"id": item["id"], "satisfied": True,
                        "evidence": [item["available_evidence"][0]], "reason": "Independent obligation assessment"}
                       for item in evidence]
        if self.mode == "obligation_missing":
            obligations.pop()
        if self.mode == "obligation_foreign":
            obligations[0]["id"] = "OB-999"
        if self.mode == "obligation_veto":
            obligations[0]["satisfied"] = False
        if self.mode == "obligation_wrong_evidence":
            obligations[0]["evidence"] = ["foreign"]
        if self.mode == "obligation_duplicate":
            obligations.append(obligations[0])
        return json.dumps({"requirements_complete": self.mode != "global_veto",
                           "constraints_preserved": True, "integration_correct": True,
                           "reason": "Independent whole-task review", "obligations": obligations})
