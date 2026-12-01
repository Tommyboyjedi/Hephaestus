import json
from pathlib import Path

from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from tests.controllers.v2_scripted_reasoning import V2ScriptedReasoning


class V2StaticRepairReasoning:
    def __init__(self, mode: str, root: Path) -> None:
        self.mode = mode
        self.base = V2ScriptedReasoning("success", root)
        self.calls: list[V2Commission] = []

    def reply(self, commission: V2Commission) -> str:
        self.calls.append(commission)
        kind = commission.kind
        if kind == V2ReasoningKind.TESTS and self.mode == "test_ruff":
            catalog = json.loads(dict(commission.facts)["approved_symbols"])
            lower = next(item["id"] for item in catalog if item["name"] == "LowerFormatter")
            return json.dumps({"scenarios": [{"mode": "logic", "description": "Lowercase",
                "symbols": [lower], "body": "unused = 1\nassert LowerFormatter().format('ÜBER') == 'über'"}]})
        if kind == V2ReasoningKind.TEST_REFACTOR:
            return self._method("test_bh_001", "assert LowerFormatter().format('ÜBER') == 'über'")
        if kind == V2ReasoningKind.IMPLEMENTATION:
            return self._method("format", self._source(commission))
        if kind == V2ReasoningKind.SOURCE_REFACTOR:
            return self._method("format", self._source(commission))
        return self.base.reply(commission)

    def _source(self, commission: V2Commission) -> str:
        if self.mode == "test_ruff":
            return "return value.lower()"
        if commission.kind == V2ReasoningKind.IMPLEMENTATION:
            body = "count: str = len(value)\nreturn value.lower() if count else ''"
            if self.mode == "both":
                return "unused = 1\n" + body
            if self.mode == "mypy":
                return body
            return "unused = 1\nreturn value.lower()"
        finding = dict(commission.facts)["selected_finding"]
        if self.mode == "new_finding":
            return "other = 1\nreturn value.lower()"
        if self.mode == "regression":
            return "return value.upper()"
        if self.mode == "both" and finding.startswith("RUFF "):
            return "count: str = len(value)\nreturn value.lower() if count else ''"
        if finding.startswith("MYPY "):
            return "count: int = len(value)\nreturn value.lower() if count else ''"
        return "return value.lower()"

    def _method(self, name: str, body: str) -> str:
        return json.dumps({"methods": [{"method": name, "body": body}]})
