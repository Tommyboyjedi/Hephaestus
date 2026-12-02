import re
from dataclasses import replace

from hephaestus.data_classes.engineering.v2_gate_event import V2GateEvent
from hephaestus.data_classes.engineering.v2_leaf_state import V2LeafState
from hephaestus.enums.v2_gate_outcome import V2GateOutcome
from hephaestus.enums.v2_leaf_phase import V2LeafPhase
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.v2_leaf_recovery_port import V2LeafRecoveryPort


class V2LeafTransition:
    def __init__(self, recovery: V2LeafRecoveryPort) -> None:
        self.recovery = recovery

    def advance(self, state: V2LeafState, event: V2GateEvent) -> V2LeafState:
        self._validate(state, event)
        revised = replace(state, sequence=event.sequence, candidate=event.after,
                          diagnostic=state.diagnostic if state.phase == V2LeafPhase.ROLLBACK else event.diagnostic)
        if state.phase == V2LeafPhase.ROLLBACK:
            return self.recovery.restore(revised, event)
        if event.outcome not in (V2GateOutcome.PASS, V2GateOutcome.SATISFIED):
            return self.recovery.reject(revised, event)
        return self._pass(revised, event)

    def _validate(self, state: V2LeafState, event: V2GateEvent) -> None:
        phase = state.phase
        if phase in (V2LeafPhase.VERIFIED, V2LeafPhase.BLOCKED, V2LeafPhase.SUBDIVISION_REQUIRED):
            raise EngineeringError("V2 terminal leaf cannot transition")
        if event.sequence != state.sequence + 1 or event.phase != phase or event.before != state.candidate:
            raise EngineeringError("V2 gate event is stale or out of sequence")
        if not event.evidence.strip() or not re.fullmatch(r"[a-f0-9]{64}", event.after):
            raise EngineeringError("V2 gate requires controller evidence and candidate identity")
        mutations = (V2LeafPhase.DESIGN, V2LeafPhase.TEST_RENDER, V2LeafPhase.TEST_COMPLIANCE,
                     V2LeafPhase.IMPLEMENTATION, V2LeafPhase.SOURCE_COMPLIANCE, V2LeafPhase.ROLLBACK)
        if phase not in mutations and event.before != event.after:
            raise EngineeringError("V2 read-only gate changed candidate")
        if event.outcome == V2GateOutcome.SATISFIED and phase not in (V2LeafPhase.RED, V2LeafPhase.RECHECK_RED):
            raise EngineeringError("Only structured red may report an already-satisfied behaviour")
        if (phase in (V2LeafPhase.ORACLE, V2LeafPhase.RECHECK_ORACLE)
                and (not event.test_manifest or event.test_manifest in state.vetoed_tests)):
            raise EngineeringError("V2 oracle cannot reconsider missing or unchanged vetoed tests")
        if state.frozen_tests and phase != V2LeafPhase.ROLLBACK and event.test_manifest != state.frozen_tests:
            raise EngineeringError("V2 gate changed frozen tests")
        self._validate_tests(state, event)

    def _validate_tests(self, state: V2LeafState, event: V2GateEvent) -> None:
        phase = state.phase
        if phase in (V2LeafPhase.TEST_RENDER, V2LeafPhase.TEST_COMPLIANCE):
            if event.outcome == V2GateOutcome.PASS and not re.fullmatch(r"[a-f0-9]{64}", event.test_manifest):
                raise EngineeringError("V2 rendered tests require a manifest fingerprint")
            if phase == V2LeafPhase.TEST_RENDER and event.outcome == V2GateOutcome.PASS and event.before == event.after:
                raise EngineeringError("V2 test rendering did not add tests")
            if phase == V2LeafPhase.TEST_COMPLIANCE and event.before == event.after and event.test_manifest != state.observed_tests:
                raise EngineeringError("Unchanged candidate has inconsistent test fingerprint")
        if (phase in (V2LeafPhase.RED, V2LeafPhase.ORACLE, V2LeafPhase.RECHECK_RED, V2LeafPhase.RECHECK_ORACLE)
                and event.test_manifest != state.observed_tests):
            raise EngineeringError("V2 gate does not refer to observed tests")

    def _pass(self, state: V2LeafState, event: V2GateEvent) -> V2LeafState:
        phase = state.phase
        if phase == V2LeafPhase.DESIGN:
            return replace(state, design_checkpoint=event.after, phase=V2LeafPhase.TEST_RENDER)
        if phase == V2LeafPhase.TEST_RENDER:
            return replace(state, phase=V2LeafPhase.RED, observed_tests=event.test_manifest)
        if phase in (V2LeafPhase.RED, V2LeafPhase.RECHECK_RED):
            return self._red(state, event)
        if phase == V2LeafPhase.TEST_COMPLIANCE:
            return self._test_compliance(state, event)
        if phase == V2LeafPhase.RECHECK_ORACLE:
            return replace(state, phase=V2LeafPhase.TEST_COMPLIANCE)
        if phase == V2LeafPhase.SOURCE_COMPLIANCE:
            changed = event.before != event.after
            return replace(state, phase=V2LeafPhase.RECHECK_GREEN, source_recheck_pending=changed,
                           source_refactors=state.source_refactors + int(changed))
        if phase == V2LeafPhase.RECHECK_GREEN and state.source_recheck_pending:
            return replace(state, phase=V2LeafPhase.SOURCE_COMPLIANCE, source_recheck_pending=False)
        next_phase = {
            V2LeafPhase.ORACLE: V2LeafPhase.TEST_COMPLIANCE,
            V2LeafPhase.IMPLEMENTATION: V2LeafPhase.GREEN,
            V2LeafPhase.GREEN: V2LeafPhase.SOURCE_COMPLIANCE,
            V2LeafPhase.RECHECK_GREEN: V2LeafPhase.FINAL_REVIEW,
            V2LeafPhase.FINAL_REVIEW: V2LeafPhase.VERIFIED,
        }
        if phase not in next_phase:
            raise EngineeringError("Unknown V2 success transition")
        return replace(state, phase=next_phase[phase])

    def _red(self, state: V2LeafState, event: V2GateEvent) -> V2LeafState:
        satisfied = event.outcome == V2GateOutcome.SATISFIED
        if state.phase == V2LeafPhase.RECHECK_RED and satisfied != state.already_satisfied:
            raise EngineeringError("V2 test compliance changed established red outcome")
        phase = V2LeafPhase.ORACLE if state.phase == V2LeafPhase.RED else V2LeafPhase.RECHECK_ORACLE
        return replace(state, phase=phase, already_satisfied=satisfied)

    def _test_compliance(self, state: V2LeafState, event: V2GateEvent) -> V2LeafState:
        if event.before != event.after:
            return replace(state, phase=V2LeafPhase.RECHECK_RED, observed_tests=event.test_manifest,
                           test_refactors=state.test_refactors + 1)
        return self._freeze(state, event)

    def _freeze(self, state: V2LeafState, event: V2GateEvent) -> V2LeafState:
        if not event.test_manifest.strip():
            raise EngineeringError("V2 test freeze requires manifest identity")
        phase = V2LeafPhase.GREEN if state.already_satisfied else V2LeafPhase.IMPLEMENTATION
        return replace(state, phase=phase, frozen_tests=event.test_manifest,
                       implementation_checkpoint=event.after)
