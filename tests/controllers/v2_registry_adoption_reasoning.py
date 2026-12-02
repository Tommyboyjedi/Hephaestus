import json
from pathlib import Path

from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from tests.controllers.v2_campaign_reasoning import V2CampaignReasoning


class V2RegistryAdoptionReasoning:
    def __init__(self, mode: str, root: Path) -> None:
        self.mode = mode
        self.root = root
        self.base = V2CampaignReasoning(mode)
        self.calls: list[V2Commission] = []

    def reply(self, commission: V2Commission) -> str:
        self.calls.append(commission)
        assert commission.kind != V2ReasoningKind.NORMALIZATION_REPAIR
        if commission.kind == V2ReasoningKind.NORMALIZATION_REVIEW:
            facts = dict(commission.facts)
            before = dict(json.loads(facts["original_source"]))
            after = dict(json.loads(facts["normalized_source"]))
            path = "src/demo/services/legacy_formatter.py"
            assert before[path] == after[path] == (self.root / path).read_text()
            previous = json.loads(before["architecture.json"])
            updated = json.loads(after["architecture.json"])
            assert updated["bindings"][-1]["implementation"] == "services.legacy_formatter.LegacyFormatter"
            assert len(updated["bindings"]) == len(previous["bindings"]) + 1
            assert (self.root / "architecture.json").read_text() == before["architecture.json"]
            return json.dumps({"correct_behaviour": True, "preserves_contracts": self.mode != "normalization_veto",
                               "tests_adequate": True, "reason": "Independent registry review"})
        return self.base.reply(commission)
