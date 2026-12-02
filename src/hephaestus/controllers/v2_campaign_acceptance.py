import json
from dataclasses import asdict

from hephaestus.data_classes.engineering.v2_campaign_context import V2CampaignContext
from hephaestus.data_classes.engineering.v2_campaign_review import V2CampaignReview
from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.data_classes.engineering.v2_grounded_obligation import V2GroundedObligation
from hephaestus.enums.v2_obligation_kind import V2ObligationKind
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
        baseline = request.journal.root / "campaign-baseline"
        if self.inventory.scan(baseline) != context.original_baseline:
            raise EngineeringError("V2 original preservation evidence changed")
        obligations = self._obligations(context)
        evidence = json.dumps([{"id": item.id, "kind": item.kind, "ground": asdict(item.ground),
                                "available_evidence": keys} for item, keys in obligations])
        request.journal.record("v2-obligation-evidence", json.dumps({
            "candidate": context.current.fingerprint, "obligations": json.loads(evidence)}))
        facts = (("original_task", request.task), ("frozen_plan", json.dumps(asdict(context.plan))),
                 ("changed_artifacts", json.dumps(changed)),
                 ("package_results", json.dumps([asdict(item) for item in context.packages])),
                 ("quality_evidence", json.dumps(tuple(
                     (name, (request.journal.root / name).read_text(encoding="utf-8"))
                     for name in context.quality_evidence))),
                 ("architecture_evidence", self._architecture(context)),
                 ("verification_evidence", self._verification(context)),
                 ("preservation_evidence", json.dumps({"original": asdict(context.original_baseline),
                                                       "current": asdict(context.current)})),
                 ("obligation_evidence", evidence), ("candidate", context.current.fingerprint))
        decision = self.reasoning.decide(V2Commission(V2ReasoningKind.CAMPAIGN_REVIEW, None, facts))
        if self.inventory.scan(request.root) != context.current:
            raise EngineeringError("V2 campaign changed during global review")
        if not isinstance(decision, V2CampaignReview):
            raise EngineeringError("V2 campaign Reviewer returned foreign decision")
        request.journal.record("v2-campaign-review", json.dumps({
            "candidate": context.current.fingerprint, "decision": asdict(decision)}))
        if not (decision.requirements_complete and decision.constraints_preserved and decision.integration_correct):
            return decision.reason
        return self._close(decision, obligations)

    def _obligations(self, context: V2CampaignContext) -> tuple[tuple[V2GroundedObligation, tuple[str, ...]], ...]:
        keys = {
            V2ObligationKind.ARCHITECTURE: ("architecture_evidence", "changed_artifacts", "quality_evidence"),
            V2ObligationKind.VERIFICATION: ("verification_evidence", "changed_artifacts", "quality_evidence"),
            V2ObligationKind.PRESERVATION: ("preservation_evidence", "architecture_evidence",
                                           "changed_artifacts", "quality_evidence"),
        }
        return tuple((item, keys[item.kind]) for item in context.plan.specification.constraints)

    def _close(self, decision: V2CampaignReview,
               obligations: tuple[tuple[V2GroundedObligation, tuple[str, ...]], ...]) -> str:
        expected = {item.id: keys for item, keys in obligations}
        observed = {item.id: item for item in decision.obligations}
        if len(observed) != len(decision.obligations) or set(observed) != set(expected):
            return "V2 independent obligation review is incomplete or contains foreign IDs"
        for identifier, item in observed.items():
            keys = expected[identifier]
            if (not item.evidence or keys[0] not in item.evidence or len(set(item.evidence)) != len(item.evidence)
                    or not set(item.evidence) <= set(keys)):
                return "V2 independent obligation review cites unavailable evidence: " + identifier
            if not item.satisfied:
                return "V2 obligation veto: " + identifier + ": " + item.reason
        return ""

    def _architecture(self, context: V2CampaignContext) -> str:
        request = context.request
        records = [json.loads(path.read_text()) for path in
                   sorted(request.journal.root.glob("*-v2-integrated-architecture.json"))]
        matches = [item for item in records if item["candidate"] == context.current.fingerprint]
        if not matches or any(item["findings"] for item in matches):
            raise EngineeringError("V2 final architecture evidence is absent or failed")
        return json.dumps({"original_registry": (request.journal.root / "campaign-baseline/architecture.json").read_text(),
                           "current_registry": (request.root / "architecture.json").read_text(), "audit": matches[-1]})

    def _verification(self, context: V2CampaignContext) -> str:
        journal = context.request.journal.root
        evidence: list[tuple[str, str]] = []
        for package in context.plan.packages:
            records = tuple(path for directory in (journal / package.id, journal / (package.id + "-subdivision"))
                            for path in sorted(directory.glob("*-v2-behaviour-verification.json")))
            if not records:
                raise EngineeringError("V2 package verification evidence is absent: " + package.id)
            evidence.extend((path.relative_to(journal).as_posix(), path.read_text()) for path in records)
        return json.dumps(evidence)
