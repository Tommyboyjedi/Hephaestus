import json
from dataclasses import asdict

from hephaestus.data_classes.engineering.v2_campaign_context import V2CampaignContext
from hephaestus.data_classes.engineering.v2_campaign_review import V2CampaignReview
from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.v2_reasoning_port import V2ReasoningPort
from hephaestus.interfaces.repository.inventory_port import InventoryPort


class V2CampaignAcceptance:
    def __init__(self, reasoning: V2ReasoningPort, inventory: InventoryPort) -> None:
        self.reasoning = reasoning
        self.inventory = inventory

    def assess(self, context: V2CampaignContext) -> str:
        request = context.request
        if not context.quality_evidence or self.inventory.scan(request.root) != context.current:
            raise EngineeringError("V2 global review requires current integrated quality evidence")
        paths = tuple(item.path for item in context.current.entries
                      if item.digest != request.baseline.get(item.path))
        changed = tuple((path, (request.root / path).read_text(encoding="utf-8")) for path in paths)
        facts = (("original_task", request.task), ("frozen_plan", json.dumps(asdict(context.plan))),
                 ("changed_artifacts", json.dumps(changed)),
                 ("package_results", json.dumps([asdict(item) for item in context.packages])),
                 ("quality_evidence", json.dumps(tuple(
                     (name, (request.journal.root / name).read_text(encoding="utf-8"))
                     for name in context.quality_evidence))),
                 ("candidate", context.current.fingerprint))
        decision = self.reasoning.decide(V2Commission(V2ReasoningKind.CAMPAIGN_REVIEW, None, facts))
        if self.inventory.scan(request.root) != context.current:
            raise EngineeringError("V2 campaign changed during global review")
        if not isinstance(decision, V2CampaignReview):
            raise EngineeringError("V2 campaign Reviewer returned foreign decision")
        request.journal.record("v2-campaign-review", json.dumps({
            "candidate": context.current.fingerprint, "decision": asdict(decision)}))
        if not (decision.requirements_complete and decision.constraints_preserved and decision.integration_correct):
            return decision.reason
        return ""
