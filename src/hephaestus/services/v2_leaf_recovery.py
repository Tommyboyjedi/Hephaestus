from dataclasses import replace

from hephaestus.configuration.v2_recovery_policy import V2RecoveryPolicy
from hephaestus.data_classes.engineering.v2_gate_event import V2GateEvent
from hephaestus.data_classes.engineering.v2_leaf_state import V2LeafState
from hephaestus.enums.v2_gate_outcome import V2GateOutcome
from hephaestus.enums.v2_leaf_phase import V2LeafPhase
from hephaestus.exceptions.engineering_error import EngineeringError


class V2LeafRecovery:
    def __init__(self, policy: V2RecoveryPolicy) -> None:
        self.policy = policy

    def reject(self, state: V2LeafState, event: V2GateEvent) -> V2LeafState:
        if not event.diagnostic.strip():
            raise EngineeringError("Rejected V2 gate requires a diagnostic")
        if event.outcome == V2GateOutcome.REJECT:
            if state.phase in (V2LeafPhase.ORACLE, V2LeafPhase.RECHECK_ORACLE):
                return self._test(state, event)
            if state.phase in (V2LeafPhase.GREEN, V2LeafPhase.RECHECK_GREEN) and not state.already_satisfied:
                return self._implementation(state, event)
        return self._rollback(state, (state.baseline, V2LeafPhase.BLOCKED))

    def restore(self, state: V2LeafState, event: V2GateEvent) -> V2LeafState:
        if (event.outcome != V2GateOutcome.PASS or state.resume_phase is None
                or event.after != state.rollback_target):
            raise EngineeringError("V2 rollback requires verified exact checkpoint restoration")
        resume = state.resume_phase
        if resume == V2LeafPhase.IMPLEMENTATION and event.test_manifest != state.frozen_tests:
            raise EngineeringError("V2 implementation rollback changed frozen tests")
        return replace(state, candidate=event.after, phase=resume, rollback_target="", resume_phase=None,
                       frozen_tests=state.frozen_tests if resume == V2LeafPhase.IMPLEMENTATION else "",
                       observed_tests=state.observed_tests if resume == V2LeafPhase.IMPLEMENTATION else "")

    def _test(self, state: V2LeafState, event: V2GateEvent) -> V2LeafState:
        failures = state.test_failures + 1
        revised = replace(state, test_failures=failures, already_satisfied=False,
                          vetoed_tests=(*state.vetoed_tests, event.test_manifest))
        if failures >= self.policy.test_failures:
            return self._rollback(revised, (state.baseline, V2LeafPhase.BLOCKED))
        return self._rollback(revised, (state.design_checkpoint, V2LeafPhase.TEST_RENDER))

    def _implementation(self, state: V2LeafState, event: V2GateEvent) -> V2LeafState:
        if event.after == state.implementation_checkpoint or event.after in state.rejected_implementations:
            return self._rollback(state, (state.baseline, V2LeafPhase.BLOCKED))
        failures = state.implementation_failures + 1
        revised = replace(state, implementation_failures=failures,
                          rejected_implementations=(*state.rejected_implementations, event.after))
        if failures >= self.policy.implementation_failures:
            return self._rollback(revised, (state.baseline, V2LeafPhase.SUBDIVISION_REQUIRED))
        return self._rollback(revised, (state.implementation_checkpoint, V2LeafPhase.IMPLEMENTATION))

    def _rollback(self, state: V2LeafState, target: tuple[str, V2LeafPhase]) -> V2LeafState:
        return replace(state, phase=V2LeafPhase.ROLLBACK, rollback_target=target[0], resume_phase=target[1])
