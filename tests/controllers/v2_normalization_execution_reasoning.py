import json
from pathlib import Path

from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from tests.controllers.v2_campaign_reasoning import V2CampaignReasoning


class V2NormalizationExecutionReasoning:
    def __init__(self, mode: str, root: Path) -> None:
        self.mode = mode
        self.root = root
        self.base = V2CampaignReasoning(mode)
        self.calls: list[V2Commission] = []

    def reply(self, commission: V2Commission) -> str:
        self.calls.append(commission)
        facts = dict(commission.facts)
        if commission.kind == V2ReasoningKind.NORMALIZATION_REPAIR:
            assert commission.behaviour is None
            assert "ENG-006" in facts["selected_finding"]
            methods = json.loads(facts["approved_methods"])
            assert methods in (["format"], ["render"])
            assert "elif" in facts["approved_source"]
            body = "return value.upper()" if methods == ["format"] else "return self._formatter.format(value)"
            if methods == ["render"] and self.mode == "second_regression":
                body = "return self._formatter.format('wrong')"
            if methods == ["render"] and self.mode == "second_no_progress":
                body = ("if value == 'x':\n    return self._formatter.format('x')\n"
                        "elif value == 'y':\n    return self._formatter.format('y')\n"
                        "elif value == 'z':\n    return self._formatter.format('z')\n"
                        "else:\n    return self._formatter.format(value)")
            if self.mode == "regression":
                body = "return value.lower()"
            if self.mode == "noncompliant":
                body = "unused = 1\n" + body
            method = "other" if self.mode == "foreign_method" else methods[0]
            return json.dumps({"methods": [{"method": method, "body": body}]})
        if commission.kind == V2ReasoningKind.NORMALIZATION_REVIEW:
            assert commission.behaviour is None
            assert "elif" in facts["original_source"]
            assert "return value.upper()" in facts["normalized_source"]
            assert "test_existing_upper_formatter" in facts["original_tests"]
            assert "test_existing_upper_formatter" in facts["original_test_sources"]
            assert "gitleaks" in facts["quality_evidence"]
            original = self.root / "src/demo/services/upper_formatter.py"
            assert "elif" in original.read_text()
            return json.dumps({"correct_behaviour": self.mode != "normalization_veto",
                               "preserves_contracts": True, "tests_adequate": True,
                               "reason": "Independent normalization judgment"})
        if commission.kind == V2ReasoningKind.SPECIFICATION:
            assert "elif" not in (self.root / "src/demo/services/upper_formatter.py").read_text()
        return self.base.reply(commission)
