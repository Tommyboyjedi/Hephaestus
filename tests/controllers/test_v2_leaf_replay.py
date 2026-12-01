from dataclasses import replace

import pytest

from hephaestus.configuration.v2_recovery_policy import V2RecoveryPolicy
from hephaestus.enums.v2_gate_outcome import V2GateOutcome
from hephaestus.enums.v2_leaf_phase import V2LeafPhase
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from tests.controllers.v2_leaf_fixture import V2LeafFixture


class TestV2LeafReplay:
    @pytest.mark.parametrize("satisfied", [False, True])
    def test_ordered_leaf_verification_is_deterministic(self, satisfied: bool) -> None:
        fixture = V2LeafFixture()
        event = fixture.event
        passed = V2GateOutcome.PASS
        initial = fixture.initial(satisfied)
        seq, fingerprint = (6, "c") if satisfied else (7, "e")
        implementation = () if satisfied else (event(V2LeafPhase.IMPLEMENTATION, (6, "c", "e", "d", passed)),)
        events = (*initial, *implementation,
                  event(V2LeafPhase.GREEN, (seq, fingerprint, fingerprint, "d", passed)),
                  event(V2LeafPhase.SOURCE_COMPLIANCE, (seq + 1, fingerprint, fingerprint, "d", passed)),
                  event(V2LeafPhase.RECHECK_GREEN, (seq + 2, fingerprint, fingerprint, "d", passed)),
                  event(V2LeafPhase.FINAL_REVIEW, (seq + 3, fingerprint, fingerprint, "d", passed)))
        request = fixture.request(events)
        history = Composition().replay_v2_leaf(request)
        assert history == Composition().replay_v2_leaf(request)
        assert history[-1].phase == V2LeafPhase.VERIFIED
        assert history[-1].frozen_tests == "d" * 64
        assert any(state.phase == V2LeafPhase.IMPLEMENTATION for state in history) is not satisfied
        assert history[-1].sequence == len(events)
        assert history[-1].phase.value != "accepted"

    @pytest.mark.parametrize("defect", ["sequence", "phase", "before", "after", "evidence", "tests", "satisfied"])
    def test_invalid_observation_fails_closed(self, defect: str) -> None:
        fixture = V2LeafFixture()
        events = fixture.initial()
        last = events[-2]
        variants = {
            "sequence": replace(last, sequence=99),
            "phase": replace(last, phase=V2LeafPhase.GREEN),
            "before": replace(last, before="f" * 64),
            "after": replace(last, after="f" * 64),
            "evidence": replace(last, evidence=""),
            "tests": replace(last, test_manifest="f" * 64),
            "satisfied": replace(last, outcome=V2GateOutcome.SATISFIED),
        }
        with pytest.raises(EngineeringError):
            Composition().replay_v2_leaf(fixture.request((*events[:3], variants[defect])))

    def test_test_refactor_requires_independent_red_and_oracle_recheck(self) -> None:
        fixture = V2LeafFixture()
        event = fixture.event
        passed = V2GateOutcome.PASS
        initial = fixture.initial()[:4]
        events = (*initial, event(V2LeafPhase.TEST_COMPLIANCE, (5, "c", "e", "f", passed)))
        assert Composition().replay_v2_leaf(fixture.request(events))[-1].phase == V2LeafPhase.RECHECK_RED
        with pytest.raises(EngineeringError, match="established red"):
            Composition().replay_v2_leaf(fixture.request((*events,
                event(V2LeafPhase.RECHECK_RED, (6, "e", "e", "f", V2GateOutcome.SATISFIED)))))
        events += (event(V2LeafPhase.RECHECK_RED, (6, "e", "e", "f", passed)),)
        assert Composition().replay_v2_leaf(fixture.request(events))[-1].phase == V2LeafPhase.RECHECK_ORACLE
        events += (event(V2LeafPhase.RECHECK_ORACLE, (7, "e", "e", "f", passed)),)
        state = Composition().replay_v2_leaf(fixture.request(events))[-1]
        assert state.phase == V2LeafPhase.TEST_COMPLIANCE and not state.frozen_tests
        assert state.test_refactors == 1
        events += (event(V2LeafPhase.TEST_COMPLIANCE, (8, "e", "e", "f", passed)),)
        state = Composition().replay_v2_leaf(fixture.request(events))[-1]
        assert state.phase == V2LeafPhase.IMPLEMENTATION and state.frozen_tests == "f" * 64

    def test_frozen_tests_cannot_change(self) -> None:
        fixture = V2LeafFixture()
        event = fixture.event(V2LeafPhase.IMPLEMENTATION, (6, "c", "e", "f", V2GateOutcome.PASS))
        with pytest.raises(EngineeringError, match="frozen tests"):
            Composition().replay_v2_leaf(fixture.request((*fixture.initial(), event)))

    @pytest.mark.parametrize("limit", [0, 129])
    def test_invalid_replay_budget(self, limit: int) -> None:
        request = replace(V2LeafFixture().request(()), policy=V2RecoveryPolicy(events=limit))
        with pytest.raises(EngineeringError, match="bounded recovery"):
            Composition().replay_v2_leaf(request)
