import json
import re
from dataclasses import asdict, replace

from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.data_classes.engineering.v2_final_decision import V2FinalDecision
from hephaestus.data_classes.engineering.v2_leaf_context import V2LeafContext
from hephaestus.data_classes.engineering.v2_leaf_step import V2LeafStep
from hephaestus.data_classes.engineering.v2_oracle_decision import V2OracleDecision
from hephaestus.enums.v2_gate_outcome import V2GateOutcome
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.v2_reasoning_port import V2ReasoningPort
from hephaestus.interfaces.repository.inventory_port import InventoryPort


class V2PackageReview:
    def __init__(self, reasoning: V2ReasoningPort, inventory: InventoryPort) -> None:
        self.reasoning = reasoning
        self.inventory = inventory

    def oracle(self, context: V2LeafContext) -> V2LeafStep:
        request = context.request
        self._verify_candidate(context)
        if not context.behaviour_tests or context.latest_run is None or context.design is None:
            raise EngineeringError("V2 oracle requires actual rendered tests and structured red")
        facts = (("campaign_context", request.campaign_context), ("actual_tests", (request.root / request.test_path).read_text(encoding="utf-8")),
                 ("red_evidence", json.dumps(asdict(context.latest_run))),
                 ("approved_scaffold", context.design.deferred_scaffold.content or ""),
                 ("approved_composition", json.dumps([asdict(item) for item in context.design.composition_files])),
                 ("implementation_absent", str(not (request.root / request.implementation_path).exists()).lower()),
                 ("approved_methods", json.dumps(context.design.symbol.methods)))
        reasons = []
        for group in context.behaviour_tests:
            if group in context.rejected_oracles:
                raise EngineeringError("V2 unchanged vetoed behaviour test cannot be recommissioned")
            decision = self.reasoning.decide(V2Commission(
                V2ReasoningKind.ORACLE, group.behaviour, (*facts, ("selectors", json.dumps(group.selectors))),
                context.state.diagnostic))
            self._verify_candidate(context)
            if not isinstance(decision, V2OracleDecision):
                raise EngineeringError("V2 oracle returned a foreign decision")
            request.journal.record("v2-behaviour-oracle", json.dumps({
                "tests": asdict(group), "decision": asdict(decision), "run": context.latest_run.evidence}))
            if not (decision.correct_expectations and decision.relevant_to_behaviour
                    and decision.can_execute_after_implementation):
                methods = tuple(selector.rsplit("::", 1)[-1] for selector in group.selectors)
                if not any(re.search(r"\b" + re.escape(method) + r"\b", decision.reason) for method in methods):
                    return V2LeafStep(context, V2GateOutcome.INVALID, "Oracle veto must identify an actual test method")
                revised = replace(context, rejected_oracles=(*context.rejected_oracles, group))
                return V2LeafStep(revised, V2GateOutcome.REJECT, decision.reason)
            reasons.append(decision.reason)
        return V2LeafStep(context, V2GateOutcome.PASS, evidence="; ".join(reasons))

    def final_review(self, context: V2LeafContext) -> V2LeafStep:
        request = context.request
        self._verify_candidate(context)
        if context.latest_run is None or not context.state.frozen_tests or not context.behaviour_tests:
            raise EngineeringError("V2 final review requires frozen tests and verified green")
        facts = (("campaign_context", request.campaign_context), ("actual_tests", (request.root / request.test_path).read_text(encoding="utf-8")),
                 ("actual_implementation", (request.root / request.implementation_path).read_text(encoding="utf-8")),
                 ("actual_composition", json.dumps([(path, (request.root / path).read_text(encoding="utf-8"))
                                                   for path in request.source_paths if path != request.implementation_path])),
                 ("green_evidence", json.dumps(asdict(context.latest_run))),
                 ("architecture_registry", (request.root / "architecture.json").read_text(encoding="utf-8")))
        reasons = []
        for group in context.behaviour_tests:
            decision = self.reasoning.decide(V2Commission(
                V2ReasoningKind.FINAL_REVIEW, group.behaviour, (*facts, ("selectors", json.dumps(group.selectors)))))
            self._verify_candidate(context)
            if not isinstance(decision, V2FinalDecision):
                raise EngineeringError("V2 final Reviewer returned a foreign decision")
            request.journal.record("v2-behaviour-final-review", json.dumps({
                "tests": asdict(group), "decision": asdict(decision), "run": context.latest_run.evidence}))
            if not (decision.correct_behaviour and decision.preserves_contracts and decision.tests_adequate):
                return V2LeafStep(context, V2GateOutcome.REJECT, decision.reason)
            reasons.append(decision.reason)
        return V2LeafStep(context, V2GateOutcome.PASS, evidence="; ".join(reasons))

    def record_tests(self, context: V2LeafContext) -> None:
        run = context.latest_run
        if run is None:
            raise EngineeringError("V2 behaviour evidence requires a test run")
        for group in context.behaviour_tests:
            cases = tuple(case for case in run.cases if case.selector in group.selectors)
            context.request.journal.record("v2-behaviour-verification", json.dumps({
                "behaviour": group.behaviour.id, "phase": context.state.phase,
                "fingerprint": group.fingerprint, "selectors": group.selectors,
                "cases": [asdict(case) for case in cases], "run": run.evidence}))

    def _verify_candidate(self, context: V2LeafContext) -> None:
        if self.inventory.scan(context.request.root).fingerprint != context.state.candidate:
            raise EngineeringError("V2 candidate changed during independent review")
