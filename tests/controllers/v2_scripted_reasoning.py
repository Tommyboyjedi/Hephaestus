import json
from pathlib import Path

from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind


class V2ScriptedReasoning:
    def __init__(self, mode: str, root: Path) -> None:
        self.mode = mode
        self.root = root
        self.calls: list[V2Commission] = []

    def reply(self, commission: V2Commission) -> str:
        self.calls.append(commission)
        kind = commission.kind
        count = sum(item.kind == kind for item in self.calls)
        if kind == V2ReasoningKind.DESIGN:
            return json.dumps({"existing_implementation": "services.upper_formatter.UpperFormatter",
                               "class_name": "LowerFormatter"})
        if kind == V2ReasoningKind.TESTS:
            return self._tests(commission, count)
        if kind == V2ReasoningKind.IMPLEMENTATION:
            body = "return value.lower()"
            if self.mode in ("implementation_repair", "implementation_exhaustion") and count == 1:
                body = "return value.upper()"
            if self.mode == "implementation_exhaustion" and count == 2:
                body = "return value"
            if self.mode.startswith("refactor_"):
                body = self._refactor_body(0)
            return json.dumps({"methods": [{"method": "format", "body": body}]})
        if kind == V2ReasoningKind.SOURCE_REFACTOR:
            return json.dumps({"methods": [{"method": "format", "body": self._refactor_body(count)}]})
        if kind == V2ReasoningKind.ORACLE:
            return self._oracle(count)
        return json.dumps({"correct_behaviour": self.mode != "final_veto",
                           "preserves_contracts": True, "tests_adequate": True,
                           "reason": "Independent assessment of actual implementation"})

    def _tests(self, commission: V2Commission, count: int) -> str:
        if self.mode == "invalid_wire":
            return '{"scenarios":[],"path":"unauthorized.py"}'
        catalog = json.loads(dict(commission.facts)["approved_symbols"])
        symbol = next(item["id"] for item in catalog if item["prospective"])
        expected = "über"
        if self.mode in ("oracle_repair", "oracle_exhaustion", "unchanged_veto") and count == 1:
            expected = "wrong"
        if self.mode == "oracle_exhaustion" and count == 2:
            expected = "still wrong"
        if self.mode == "unchanged_veto":
            expected = "wrong"
        return json.dumps({"scenarios": [{"mode": "call", "description": "Unicode lowercase",
            "symbol_id": symbol, "method": "format", "arguments": ["ÜBER"],
            "expected": expected, "constructor": []}]})

    def _oracle(self, count: int) -> str:
        if self.mode == "mutation":
            path = self.root / "tests/services/test_report.py"
            path.write_text(path.read_text() + "\n# unauthorized change\n")
        passed = not (self.mode in ("oracle_repair", "oracle_exhaustion", "unchanged_veto")
                      and (count == 1 or self.mode != "oracle_repair"))
        return json.dumps({"correct_expectations": passed, "relevant_to_behaviour": True,
                           "can_execute_after_implementation": True,
                           "reason": "test_bh_001: " + ("Correct expectation" if passed else "Wrong expectation")})

    def _refactor_body(self, attempt: int) -> str:
        branches = ("if value == 'a':\n    return value.lower()\n"
                    "elif value == 'b':\n    return value.lower()\n"
                    "elif value == 'c':\n    return value.lower()\n"
                    "else:\n    return value.lower()")
        if attempt == 0 and self.mode == "refactor_two":
            return ("if value == 'x':\n    value = value + ''\n"
                    "elif value == 'y':\n    value = value + ''\n"
                    "elif value == 'z':\n    value = value + ''\n"
                    "else:\n    value = value + ''\n" + branches)
        if attempt == 0 or self.mode == "refactor_no_progress":
            return branches
        if self.mode == "refactor_two" and attempt == 1:
            return branches
        if self.mode == "refactor_regression":
            return "return value.upper()"
        return "return value.lower()"
