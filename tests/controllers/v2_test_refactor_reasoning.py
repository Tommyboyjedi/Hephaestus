import json
from pathlib import Path

from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from tests.controllers.v2_scripted_reasoning import V2ScriptedReasoning


class V2TestRefactorReasoning:
    def __init__(self, mode: str, root: Path) -> None:
        self.mode = mode
        self.base = V2ScriptedReasoning("success", root)
        self.calls: list[V2Commission] = []

    def reply(self, commission: V2Commission) -> str:
        self.calls.append(commission)
        if commission.kind == V2ReasoningKind.TESTS:
            return self._tests(commission)
        if commission.kind == V2ReasoningKind.TEST_REFACTOR:
            return self._repair(commission)
        return self.base.reply(commission)

    def _tests(self, commission: V2Commission) -> str:
        catalog = json.loads(dict(commission.facts)["approved_symbols"])
        lower = next(item["id"] for item in catalog if item["name"] == "LowerFormatter")
        upper = next(item["id"] for item in catalog if item["name"] == "UpperFormatter")
        branches = ("value = 'ÜBER'\nif value == 'a':\n    value = 'A'\n"
                    "elif value == 'b':\n    value = 'B'\n"
                    "elif value == 'c':\n    value = 'C'\n"
                    "else:\n    value = 'ÜBER'\n")
        logic = branches + "assert LowerFormatter().format(value) == 'über'"
        scenarios = [{"mode": "logic", "description": "Lowercase", "symbols": [lower], "body": logic}]
        if self.mode in ("two_repairs", "red_change"):
            logic = branches + "assert UpperFormatter().format(value) == 'ÜBER'"
            scenarios.append({"mode": "logic", "description": "Existing substitution",
                              "symbols": [upper], "body": logic})
        return json.dumps({"scenarios": scenarios})

    def _repair(self, commission: V2Commission) -> str:
        facts = dict(commission.facts)
        second = "def test_bh_001_02(" in facts["selected_method"]
        name = "test_bh_001_02" if second else "test_bh_001"
        expected = "ÜBER" if second else "über"
        class_name = "UpperFormatter" if second else "LowerFormatter"
        value = "different" if second and self.mode == "red_change" else "ÜBER"
        if self.mode == "assertion_change":
            expected = "other"
        body = f"value = {value!r}\nassert {class_name}().format(value) == {expected!r}"
        if self.mode == "no_progress":
            body = ("value = 'ÜBER'\nif value == 'd':\n    value = 'D'\n"
                    "elif value == 'b':\n    value = 'B'\n"
                    "elif value == 'c':\n    value = 'C'\n"
                    "else:\n    value = 'ÜBER'\n"
                    "assert LowerFormatter().format(value) == 'über'")
        if self.mode == "foreign_method":
            name = "test_unapproved"
        return json.dumps({"methods": [{"method": name, "body": body}]})
