import json

from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from tests.controllers.v2_campaign_reasoning import V2CampaignReasoning


class V2SubdivisionReasoning:
    def __init__(self, mode: str) -> None:
        self.mode = mode
        self.base = V2CampaignReasoning("success")
        self.calls: list[V2Commission] = []

    def reply(self, commission: V2Commission) -> str:
        self.calls.append(commission)
        kind, behaviour = commission.kind, commission.behaviour
        if kind == V2ReasoningKind.SUBDIVISION:
            assert behaviour is not None and behaviour.id == "BH-002"
            return self._children(commission)
        if kind == V2ReasoningKind.SUBDIVISION_REVIEW:
            return json.dumps({"complete": True, "faithful": True, "minimal": self.mode != "review_veto",
                               "reason": "Independent assessment of smaller behaviours"})
        if kind == V2ReasoningKind.IMPLEMENTATION and behaviour is not None and behaviour.id == "BH-002":
            count = sum(item.kind == kind and item.behaviour == behaviour for item in self.calls)
            return self._implementation(count)
        if kind == V2ReasoningKind.TESTS and behaviour is not None and behaviour.id.startswith("BH-002."):
            catalog = json.loads(dict(commission.facts)["approved_symbols"])
            symbol = next(item["id"] for item in catalog if item["name"] == "TitleFormatter")
            value, expected = ("hELLO", "Hello") if behaviour.id.endswith(".1") else ("wORLD", "World")
            return json.dumps({"scenarios": [{"mode": "call", "description": "Individual word",
                "symbol_id": symbol, "method": "format", "arguments": [value],
                "expected": expected, "constructor": []}]})
        return self.base.reply(commission)

    def _children(self, commission: V2Commission) -> str:
        children = [
            {"given": "One mixed-case word beginning with h", "when": "Format",
             "then": "Capitalize that word and lowercase its suffix", "requirements": ["REQ-002.02"]},
            {"given": "One mixed-case word beginning with w", "when": "Format",
             "then": "Capitalize the second word and lowercase its suffix", "requirements": ["REQ-002.02"]},
        ]
        if self.mode == "duplicate_parent":
            assert commission.behaviour is not None
            parent = commission.behaviour
            children[0] = {"given": parent.given, "when": parent.when, "then": parent.then,
                           "requirements": ["REQ-002.02"]}
        if self.mode == "foreign_requirement":
            children[0]["requirements"] = ["REQ-001.02"]
        return json.dumps({"children": children})

    def _implementation(self, count: int) -> str:
        body = "return value.title()"
        if count == 1 or (count == 3 and self.mode == "repeated_source"):
            body = "return value.upper()"
        elif count == 2:
            body = "return value"
        elif self.mode == "child_exhaustion":
            body = "return 'Hello World'" if count == 3 else "return 'Hello World' + ''"
        return json.dumps({"methods": [{"method": "format", "body": body}]})
