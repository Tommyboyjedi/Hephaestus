import json

from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind


class V2PackageReasoning:
    def __init__(self, mode: str) -> None:
        self.mode = mode
        self.calls: list[V2Commission] = []

    def reply(self, commission: V2Commission) -> str:
        self.calls.append(commission)
        behaviour = commission.behaviour
        assert behaviour is not None
        kind = commission.kind
        count = sum(item.kind == kind and item.behaviour == behaviour for item in self.calls)
        if kind == V2ReasoningKind.DESIGN:
            return json.dumps({"existing_implementation": "services.upper_formatter.UpperFormatter",
                               "class_name": "LowerFormatter"})
        if kind == V2ReasoningKind.TESTS:
            return self._tests(commission, count)
        if kind == V2ReasoningKind.IMPLEMENTATION:
            return json.dumps({"methods": [{"method": "format", "body": "return value.lower()"}]})
        if kind == V2ReasoningKind.ORACLE:
            passed = not (behaviour.id == "BH-002" and (
                self.mode == "unchanged_sibling" or self.mode == "repair" and count == 1))
            return json.dumps({"correct_expectations": passed, "relevant_to_behaviour": True,
                               "can_execute_after_implementation": True,
                               "reason": "test_" + behaviour.id.lower().replace("-", "_") + ": expectation"})
        assert kind == V2ReasoningKind.FINAL_REVIEW, commission.facts
        return json.dumps({"correct_behaviour": not (self.mode == "final_veto" and behaviour.id == "BH-003"),
                           "preserves_contracts": True, "tests_adequate": True,
                           "reason": "Independent assessment of completed behaviour"})

    def _tests(self, commission: V2Commission, count: int) -> str:
        assert commission.behaviour is not None
        catalog = json.loads(dict(commission.facts)["approved_symbols"])
        lower = next(item["id"] for item in catalog if item["name"] == "LowerFormatter")
        if commission.behaviour.id == "BH-003":
            ids = [item["id"] for item in catalog if item["name"] in ("LowerFormatter", "Report", "UpperFormatter")]
            return json.dumps({"scenarios": [{"mode": "logic", "description": "Substitution", "symbols": ids,
                "body": "assert Report(LowerFormatter()).render('HELLO') == 'hello'\n"
                        "assert Report(UpperFormatter()).render('hello') == 'HELLO'"}]})
        empty = commission.behaviour.id == "BH-002"
        if empty and self.mode == "tester_constructor" and count == 1:
            return json.dumps({"scenarios": [{"mode": "call", "description": "Invalid direct constructor",
                "symbol_id": lower, "method": "__init__", "arguments": [], "expected": None, "constructor": []}]})
        if empty and (self.mode == "tester_persistent_guard" or self.mode == "tester_guard" and count == 1):
            return json.dumps({"scenarios": [{"mode": "logic", "description": "Invalid model guard", "symbols": [lower],
                "body": "import importlib.util\nassert importlib.util.find_spec('src.demo.services.lower_formatter')\n"
                        "from src.demo.services.lower_formatter import LowerFormatter\nassert LowerFormatter().format('') == ''"}]})
        value, expected = ("", "") if empty else ("ÜBER", "über")
        if empty and (self.mode == "unchanged_sibling" or self.mode == "repair" and count == 1):
            expected = "wrong"
        if not empty and self.mode == "unchanged_sibling" and count > 1:
            value, expected = "ABC", "abc"
        return json.dumps({"scenarios": [{"mode": "call", "description": "Formatting",
            "symbol_id": lower, "method": "format", "arguments": [value],
            "expected": expected, "constructor": []}]})
