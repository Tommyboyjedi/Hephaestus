import json
from dataclasses import asdict

from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.data_classes.engineering.v2_specification_review import V2SpecificationReview
from hephaestus.data_classes.engineering.v2_subdivision_decision import V2SubdivisionDecision
from hephaestus.data_classes.engineering.v2_subdivision_request import V2SubdivisionRequest
from hephaestus.data_classes.reports.behaviour import Behaviour
from hephaestus.enums.v2_gate_outcome import V2GateOutcome
from hephaestus.enums.v2_leaf_phase import V2LeafPhase
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.v2_reasoning_port import V2ReasoningPort
from hephaestus.interfaces.repository.inventory_port import InventoryPort


class V2Subdivision:
    def __init__(self, reasoning: V2ReasoningPort, inventory: InventoryPort) -> None:
        self.reasoning = reasoning
        self.inventory = inventory

    def plan(self, request: V2SubdivisionRequest) -> tuple[Behaviour, ...]:
        leaf, parent, failed = request.leaf, request.parent, request.failed
        seed = failed.recovery_seed
        if (seed is None or leaf.recovery_seed is not None or leaf.related_behaviours
                or failed.state.phase != V2LeafPhase.SUBDIVISION_REQUIRED
                or failed.state.implementation_failures != 2 or failed.state.candidate != leaf.baseline.fingerprint
                or failed.state.baseline != leaf.baseline.fingerprint
                or parent.behaviour != leaf.behaviour or not parent.requirements
                or tuple(group.behaviour for group in seed.groups) != (leaf.behaviour,)):
            raise EngineeringError("V2 subdivision requires one grounded parent and restored failure evidence")
        rejects = tuple(event for event in failed.events
                        if event.phase == V2LeafPhase.GREEN and event.outcome == V2GateOutcome.REJECT)
        if (len(rejects) != 2 or len(set(seed.failed_sources)) != 2
                or any(event.test_manifest != seed.frozen_manifest for event in rejects)
                or not failed.events or failed.events[-1].phase != V2LeafPhase.ROLLBACK):
            raise EngineeringError("V2 subdivision requires two distinct eligible failures")
        self._verify(request)
        facts = (("parent", json.dumps(asdict(parent))), ("campaign_context", leaf.campaign_context),
                 ("approved_tests", seed.tests.file.content or ""),
                 ("approved_scaffold", seed.design.deferred_scaffold.content or ""),
                 ("rejected_implementations", json.dumps([asdict(event) for event in rejects])),
                 ("last_failure", json.dumps(asdict(seed.last_failure))))
        decision = self.reasoning.decide(V2Commission(V2ReasoningKind.SUBDIVISION, leaf.behaviour, facts))
        self._verify(request)
        if not isinstance(decision, V2SubdivisionDecision):
            raise EngineeringError("V2 Specificator returned foreign subdivision decision")
        children = self._children(request, decision)
        review = self.reasoning.decide(V2Commission(V2ReasoningKind.SUBDIVISION_REVIEW, leaf.behaviour,
            (*facts, ("children", json.dumps([asdict(child) for child in children])))))
        self._verify(request)
        if not isinstance(review, V2SpecificationReview):
            raise EngineeringError("V2 subdivision Reviewer returned foreign decision")
        leaf.journal.record("v2-subdivision-review", json.dumps(asdict(review)))
        if not (review.complete and review.faithful and review.minimal):
            return ()
        leaf.journal.record("v2-subdivision-plan", json.dumps({
            "parent": asdict(parent), "children": [asdict(child) for child in children],
            "requirements": parent.requirements, "child_intents": [asdict(intent) for intent in decision.children],
            "frozen_manifest": seed.frozen_manifest}))
        return children

    def _children(self, request: V2SubdivisionRequest, decision: V2SubdivisionDecision) -> tuple[Behaviour, ...]:
        parent = request.parent
        original = parent.behaviour
        limit = min(3, request.leaf.policy.limits.behaviour_steps - 1)
        if not 2 <= len(decision.children) <= limit:
            raise EngineeringError("V2 subdivision requires two or three bounded children")
        seen = {self._identity((original.given, original.when, original.then))}
        children = []
        covered: set[str] = set()
        for index, intent in enumerate(decision.children, 1):
            scenario = (intent.given.strip(), intent.when.strip(), intent.then.strip())
            identity = self._identity(scenario)
            references = set(intent.requirements)
            if (not all(scenario) or identity in seen or not references
                    or len(references) != len(intent.requirements) or not references <= set(parent.requirements)):
                raise EngineeringError("V2 subdivision duplicates parent or child, or expands requirement scope")
            seen.add(identity)
            covered.update(references)
            children.append(Behaviour(f"{original.id}.{index}", *scenario, original.request_excerpt))
        if covered != set(parent.requirements):
            raise EngineeringError("V2 subdivision omits parent requirements")
        return tuple(children)

    def _identity(self, scenario: tuple[str, str, str]) -> tuple[str, ...]:
        return tuple(" ".join(part.casefold().split()) for part in scenario)

    def _verify(self, request: V2SubdivisionRequest) -> None:
        if self.inventory.scan(request.leaf.root) != request.leaf.baseline:
            raise EngineeringError("V2 subdivision changed restored parent baseline")
