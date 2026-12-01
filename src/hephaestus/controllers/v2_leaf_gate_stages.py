import ast
import json
import re
from dataclasses import asdict, replace

from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.data_classes.engineering.v2_final_decision import V2FinalDecision
from hephaestus.data_classes.engineering.v2_leaf_context import V2LeafContext
from hephaestus.data_classes.engineering.v2_leaf_gate_services import V2LeafGateServices
from hephaestus.data_classes.engineering.v2_leaf_request import V2LeafRequest
from hephaestus.data_classes.engineering.v2_leaf_step import V2LeafStep
from hephaestus.data_classes.engineering.v2_oracle_decision import V2OracleDecision
from hephaestus.data_classes.verification.v2_test_expectation import V2TestExpectation
from hephaestus.data_classes.verification.v2_test_run import V2TestRun
from hephaestus.data_classes.verification.v2_verification_request import V2VerificationRequest
from hephaestus.enums.v2_gate_outcome import V2GateOutcome
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from hephaestus.exceptions.engineering_error import EngineeringError


class V2LeafGateStages:
    def __init__(self, services: V2LeafGateServices) -> None:
        self.services = services

    def baseline(self, request: V2LeafRequest) -> V2TestRun:
        issues = self.services.compliance.inspect(request.root)
        if issues:
            raise EngineeringError("V2 baseline is noncompliant: " + "; ".join(issues))
        run = self.services.verification.pytest(V2VerificationRequest(
            request.root, request.journal, request.policy.red))
        if run.code or run.defects or not run.cases or any(case.status != "pass" for case in run.cases):
            raise EngineeringError("V2 baseline is not structured green")
        return run

    def verify(self, context: V2LeafContext) -> V2LeafStep:
        request = context.request
        if context.tests is None:
            raise EngineeringError("V2 verification requires commissioned selectors")
        run = self.services.verification.pytest(V2VerificationRequest(
            request.root, request.journal, request.policy.red))
        verdict = self.services.judgment.assess(run, V2TestExpectation(
            context.state.phase, context.baseline_run, context.tests.selectors, request.policy.red_codes))
        return V2LeafStep(replace(context, latest_run=run), verdict.outcome, verdict.diagnostic, run.evidence)

    def oracle(self, context: V2LeafContext) -> V2LeafStep:
        request = context.request
        if context.tests is None or context.latest_run is None or context.design is None:
            raise EngineeringError("V2 oracle requires actual rendered tests and structured red")
        facts = (("actual_tests", (request.root / request.test_path).read_text(encoding="utf-8")),
                 ("selectors", json.dumps(context.tests.selectors)),
                 ("red_evidence", json.dumps(asdict(context.latest_run))),
                 ("approved_scaffold", context.design.deferred_scaffold.content or ""),
                 ("implementation_absent", str(not (request.root / request.source_path).exists()).lower()))
        decision = self.services.reasoning.decide(V2Commission(
            V2ReasoningKind.ORACLE, request.behaviour, facts, context.state.diagnostic))
        if not isinstance(decision, V2OracleDecision):
            raise EngineeringError("V2 oracle returned a foreign decision")
        if decision.correct_expectations and decision.relevant_to_behaviour and decision.can_execute_after_implementation:
            return V2LeafStep(context, V2GateOutcome.PASS, evidence=decision.reason)
        methods = tuple(selector.rsplit("::", 1)[-1] for selector in context.tests.selectors)
        if not any(re.search(r"\b" + re.escape(method) + r"\b", decision.reason) for method in methods):
            return V2LeafStep(context, V2GateOutcome.INVALID, "Oracle veto must identify an actual test method")
        return V2LeafStep(context, V2GateOutcome.REJECT, decision.reason)

    def test_compliance(self, context: V2LeafContext) -> V2LeafStep:
        request = context.request
        tree = ast.parse((request.root / request.test_path).read_text(encoding="utf-8"))
        issues = (*self.services.syntax.inspect(tree, "test"),
                  *self.services.syntax.inspect_package(request.test_path, tree),
                  *self.services.syntax.inspect_mirror(request.test_path, (request.source_path,)))
        return self._compliance(context, issues)

    def source_compliance(self, context: V2LeafContext) -> V2LeafStep:
        return self._compliance(context, self.services.compliance.inspect(context.request.root))

    def final_review(self, context: V2LeafContext) -> V2LeafStep:
        request = context.request
        if context.latest_run is None or not context.state.frozen_tests:
            raise EngineeringError("V2 final review requires frozen tests and verified green")
        facts = (("actual_tests", (request.root / request.test_path).read_text(encoding="utf-8")),
                 ("actual_implementation", (request.root / request.source_path).read_text(encoding="utf-8")),
                 ("green_evidence", json.dumps(asdict(context.latest_run))),
                 ("architecture_registry", (request.root / "architecture.json").read_text(encoding="utf-8")))
        decision = self.services.reasoning.decide(V2Commission(V2ReasoningKind.FINAL_REVIEW,
                                                               request.behaviour, facts))
        if not isinstance(decision, V2FinalDecision):
            raise EngineeringError("V2 final Reviewer returned a foreign decision")
        if decision.correct_behaviour and decision.preserves_contracts and decision.tests_adequate:
            return V2LeafStep(context, V2GateOutcome.PASS, evidence=decision.reason)
        return V2LeafStep(context, V2GateOutcome.REJECT, decision.reason)

    def _compliance(self, context: V2LeafContext, issues: tuple[str, ...]) -> V2LeafStep:
        if issues:
            return V2LeafStep(context, V2GateOutcome.INVALID, "; ".join(issues))
        return V2LeafStep(context, V2GateOutcome.PASS)
