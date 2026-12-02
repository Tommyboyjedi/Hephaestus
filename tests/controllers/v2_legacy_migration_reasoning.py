import json
from pathlib import Path

from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from tests.controllers.v2_campaign_reasoning import V2CampaignReasoning


class V2LegacyMigrationReasoning:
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
            implementation = "src/demo/services/upper_formatter.py"
            consumer = "src/demo/services/report.py"
            protocol = "src/demo/interfaces/formatter.py"
            assert before[implementation] == after[implementation] == (self.root / implementation).read_text()
            assert before[protocol] is None
            assert "class Formatter(Protocol)" in after[protocol]
            assert before[consumer].replace("services.upper_formatter import UpperFormatter",
                "interfaces.formatter import Formatter").replace("formatter: UpperFormatter",
                "formatter: Formatter") == after[consumer]
            assert (self.root / consumer).read_text() == before[consumer]
            assert not (self.root / protocol).exists()
            return json.dumps({"correct_behaviour": True, "preserves_contracts": self.mode != "normalization_veto",
                               "tests_adequate": True, "reason": "Independent migration review"})
        return self.base.reply(commission)
