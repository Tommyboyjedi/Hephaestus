from dataclasses import replace

from hephaestus.data_classes.engineering.v2_leaf_context import V2LeafContext
from hephaestus.data_classes.engineering.v2_leaf_gate_services import V2LeafGateServices
from hephaestus.data_classes.engineering.v2_leaf_request import V2LeafRequest
from hephaestus.data_classes.engineering.v2_leaf_step import V2LeafStep
from hephaestus.data_classes.verification.v2_test_expectation import V2TestExpectation
from hephaestus.data_classes.verification.v2_test_run import V2TestRun
from hephaestus.data_classes.verification.v2_verification_request import V2VerificationRequest
from hephaestus.enums.v2_gate_outcome import V2GateOutcome
from hephaestus.enums.v2_leaf_phase import V2LeafPhase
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
        if request.composition is not None and verdict.outcome == V2GateOutcome.SATISFIED:
            return V2LeafStep(context, V2GateOutcome.INVALID, "V2 composition must demonstrate missing dependency red", run.evidence)
        if request.existing is not None and verdict.outcome == V2GateOutcome.SATISFIED:
            return V2LeafStep(context, V2GateOutcome.INVALID, "V2 existing edit requires genuine failing red", run.evidence)
        if context.state.phase == V2LeafPhase.RECHECK_RED and context.latest_run is not None:
            previous = tuple((case.selector, case.status) for case in context.latest_run.cases)
            observed = tuple((case.selector, case.status) for case in run.cases)
            if previous != observed:
                return V2LeafStep(context, V2GateOutcome.INVALID, "V2 test repair changed individual red outcomes", run.evidence)
        self.services.package_review.record_tests(replace(context, latest_run=run))
        return V2LeafStep(replace(context, latest_run=run), verdict.outcome, verdict.diagnostic, run.evidence)

    def oracle(self, context: V2LeafContext) -> V2LeafStep:
        return self.services.package_review.oracle(context)

    def test_compliance(self, context: V2LeafContext) -> V2LeafStep:
        issues = self.services.findings.inspect(context.request, True)
        if issues:
            return self.services.test_refactor.repair(context, issues)
        return V2LeafStep(context, V2GateOutcome.PASS)

    def source_compliance(self, context: V2LeafContext) -> V2LeafStep:
        issues = self.services.findings.inspect(context.request, False)
        if issues:
            return self.services.refactor.repair(context, issues)
        return V2LeafStep(context, V2GateOutcome.PASS)

    def final_review(self, context: V2LeafContext) -> V2LeafStep:
        return self.services.package_review.final_review(context)

