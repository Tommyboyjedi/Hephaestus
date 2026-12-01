import json
from pathlib import Path

from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from tests.controllers.v2_campaign_reasoning import V2CampaignReasoning


class V2CompositionCampaignReasoning:
    def __init__(self, mode: str, root: Path) -> None:
        self.mode = mode
        self.root = root
        self.base = V2CampaignReasoning(mode)
        self.calls: list[V2Commission] = []

    def reply(self, commission: V2Commission) -> str:
        self.calls.append(commission)
        kind, behaviour = commission.kind, commission.behaviour
        if kind == V2ReasoningKind.COMPOSITION_DESIGN:
            return self._design()
        if behaviour is None or behaviour.id != "BH-002":
            return self.base.reply(commission)
        if kind == V2ReasoningKind.TESTS:
            return self._tests(commission)
        if kind in (V2ReasoningKind.IMPLEMENTATION, V2ReasoningKind.SOURCE_REFACTOR):
            return self._implementation(commission)
        return self.base.reply(commission)

    def _design(self) -> str:
        result = {"existing_implementation": "services.upper_formatter.UpperFormatter",
                  "class_name": "TitleFormatter", "protocol_name": "CaseNormalizer",
                  "implementation_name": "TitleNormalizer", "method_names": ["normalize"]}
        if self.mode == "invalid_design":
            result["protocol_name"] = "Formatter"
        if self.mode == "foreign_path":
            result["protocol_path"] = "src/demo/interfaces/foreign.py"
        return json.dumps(result)

    def _tests(self, commission: V2Commission) -> str:
        assert (self.root / "src/demo/interfaces/case_normalizer.py").is_file()
        assert (self.root / "src/demo/services/title_formatter.py").is_file()
        assert not (self.root / "src/demo/services/title_normalizer.py").exists()
        facts = dict(commission.facts)
        assert "class CaseNormalizer(Protocol)" in facts["approved_composition"]
        catalog = json.loads(facts["approved_symbols"])
        names = ("TitleFormatter", "TitleNormalizer", "Report")
        ids = [item["id"] for item in catalog if item["name"] in names]
        assert len(ids) == 3
        body = ("formatter = TitleFormatter(TitleNormalizer())\n"
                "assert Report(formatter).render('hELLO wORLD') == 'Hello World'\n"
                "assert formatter.format('') == ''")
        return json.dumps({"scenarios": [{"mode": "logic", "description": "Injected dependency",
                                        "symbols": ids, "body": body}]})

    def _implementation(self, commission: V2Commission) -> str:
        facts = dict(commission.facts)
        if commission.kind == V2ReasoningKind.IMPLEMENTATION:
            assert "class TitleNormalizer:" in facts["approved_scaffold"]
            assert "class CaseNormalizer(Protocol)" in facts["approved_composition"]
            assert not (self.root / "src/demo/services/title_normalizer.py").exists()
        else:
            assert "title_normalizer.py::normalize" in facts["selected_finding"]
        count = sum(call.kind == V2ReasoningKind.IMPLEMENTATION and call.behaviour == commission.behaviour
                    for call in self.calls)
        body = "return value.title()"
        if self.mode == "retry" and count == 1:
            body = "return value.upper()"
        if self.mode == "refactor" and commission.kind == V2ReasoningKind.IMPLEMENTATION:
            body = "unused = 1\nreturn value.title()"
        return json.dumps({"methods": [{"method": "normalize", "body": body}]})
