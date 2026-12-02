import json
from pathlib import Path

from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from tests.controllers.v2_campaign_reasoning import V2CampaignReasoning


class V2ExistingCampaignReasoning:
    def __init__(self, mode: str, root: Path) -> None:
        self.mode = mode
        self.root = root
        self.base = V2CampaignReasoning(mode)
        self.calls: list[V2Commission] = []

    def reply(self, commission: V2Commission) -> str:
        self.calls.append(commission)
        kind, behaviour = commission.kind, commission.behaviour
        if kind == V2ReasoningKind.SPECIFICATION:
            return json.dumps({"behaviours": [
                {"given": "Unicode uppercase", "when": "Format", "then": "Lowercase",
                 "requirements": [{"requirement": "REQ-001", "excerpt": "Unicode lowercase."}]},
                {"given": "Padded text", "when": "Format using UpperFormatter", "then": "Trim and uppercase",
                 "requirements": [{"requirement": "REQ-002", "excerpt": "Modify UpperFormatter.format to trim surrounding whitespace and uppercase."}]}],
                "constraints": [
                    {"kind": "architecture", "requirement": "REQ-001", "excerpt": "Add LowerFormatter implementing Formatter"},
                    {"kind": "preservation", "requirement": "REQ-002", "excerpt": "Preserve existing architecture and original tests."}],
                "context": []})
        if behaviour is None or behaviour.id != "BH-002":
            return self.base.reply(commission)
        if kind == V2ReasoningKind.TESTS:
            return self._tests(commission)
        if kind in (V2ReasoningKind.IMPLEMENTATION, V2ReasoningKind.SOURCE_REFACTOR):
            return self._implementation(commission)
        return self.base.reply(commission)

    def _tests(self, commission: V2Commission) -> str:
        facts = dict(commission.facts)
        assert facts["implementation_absent"] == "false"
        assert json.loads(facts["approved_methods"]) == ["format"]
        catalog = json.loads(facts["approved_symbols"])
        symbol = next(item for item in catalog if item["name"] == "UpperFormatter")
        assert not symbol["prospective"]
        assert (self.root / symbol["path"]).read_text() == facts["approved_scaffold"]
        argument = "Hello" if self.mode == "satisfied" else "  Hello  "
        return json.dumps({"scenarios": [{"mode": "call", "description": "Trim and uppercase",
            "symbol_id": symbol["id"], "method": "format", "arguments": [argument],
            "expected": "HELLO", "constructor": []}]})

    def _implementation(self, commission: V2Commission) -> str:
        facts = dict(commission.facts)
        assert json.loads(facts["approved_methods"]) == ["format"]
        if commission.kind == V2ReasoningKind.IMPLEMENTATION:
            assert (self.root / "src/demo/services/upper_formatter.py").read_text() == facts["approved_scaffold"]
        count = sum(call.kind == V2ReasoningKind.IMPLEMENTATION and call.behaviour == commission.behaviour
                    for call in self.calls)
        body = "return value.strip().upper()"
        if self.mode == "retry" and count == 1:
            body = "return value.upper().rstrip()"
        if self.mode == "refactor" and commission.kind == V2ReasoningKind.IMPLEMENTATION:
            body = "unused = 1\n" + body
        if self.mode == "regression":
            body = "return value.strip().lower()"
        method = "unapproved" if self.mode == "foreign_method" else "format"
        return json.dumps({"methods": [{"method": method, "body": body}]})
