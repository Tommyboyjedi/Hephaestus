import pytest

from hephaestus.enums.v2_gate_outcome import V2GateOutcome
from hephaestus.enums.v2_leaf_phase import V2LeafPhase
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from tests.controllers.v2_leaf_fixture import V2LeafFixture


class TestV2LeafRecovery:
    @pytest.mark.parametrize("same_tests", [False, True])
    def test_oracle_veto_is_binding_and_never_subdivides(self, same_tests: bool) -> None:
        fixture = V2LeafFixture()
        event = fixture.event
        passed, rejected = V2GateOutcome.PASS, V2GateOutcome.REJECT
        events = (*fixture.initial()[:3],
                  event(V2LeafPhase.ORACLE, (4, "c", "c", "d", rejected)))
        pending = Composition().replay_v2_leaf(fixture.request(events))[-1]
        assert pending.phase == V2LeafPhase.ROLLBACK and pending.rollback_target == "b" * 64
        with pytest.raises(EngineeringError, match="exact checkpoint"):
            Composition().replay_v2_leaf(fixture.request((*events,
                event(V2LeafPhase.ROLLBACK, (5, "c", "a", "", passed)))))
        tests = "d" if same_tests else "f"
        events += (event(V2LeafPhase.ROLLBACK, (5, "c", "b", "", passed)),
                   event(V2LeafPhase.TEST_RENDER, (6, "b", "e", tests, passed)),
                   event(V2LeafPhase.RED, (7, "e", "e", tests, passed)))
        if same_tests:
            with pytest.raises(EngineeringError, match="unchanged vetoed"):
                Composition().replay_v2_leaf(fixture.request((*events,
                    event(V2LeafPhase.ORACLE, (8, "e", "e", tests, passed)))))
            return
        events += (event(V2LeafPhase.ORACLE, (8, "e", "e", tests, rejected)),
                   event(V2LeafPhase.ROLLBACK, (9, "e", "a", "", passed)))
        state = Composition().replay_v2_leaf(fixture.request(events))[-1]
        assert state.phase == V2LeafPhase.BLOCKED and state.test_failures == 2

    @pytest.mark.parametrize("distinct", [True, False])
    def test_only_distinct_implementation_failures_authorize_subdivision(self, distinct: bool) -> None:
        fixture = V2LeafFixture()
        event = fixture.event
        passed, rejected = V2GateOutcome.PASS, V2GateOutcome.REJECT
        second = "f" if distinct else "e"
        events = (*fixture.initial(),
                  event(V2LeafPhase.IMPLEMENTATION, (6, "c", "e", "d", passed)),
                  event(V2LeafPhase.GREEN, (7, "e", "e", "d", rejected)))
        pending = Composition().replay_v2_leaf(fixture.request(events))[-1]
        assert pending.rollback_target == "c" * 64 and pending.resume_phase == V2LeafPhase.IMPLEMENTATION
        with pytest.raises(EngineeringError, match="rollback changed frozen tests"):
            Composition().replay_v2_leaf(fixture.request((*events,
                event(V2LeafPhase.ROLLBACK, (8, "e", "c", "f", passed)))))
        events += (event(V2LeafPhase.ROLLBACK, (8, "e", "c", "d", passed)),
                   event(V2LeafPhase.IMPLEMENTATION, (9, "c", second, "d", passed)),
                   event(V2LeafPhase.GREEN, (10, second, second, "d", rejected)),
                   event(V2LeafPhase.ROLLBACK, (11, second, "a", "", passed)))
        state = Composition().replay_v2_leaf(fixture.request(events))[-1]
        assert state.phase == (V2LeafPhase.SUBDIVISION_REQUIRED if distinct else V2LeafPhase.BLOCKED)
        assert state.implementation_failures == (2 if distinct else 1)
        with pytest.raises(EngineeringError, match="terminal"):
            Composition().replay_v2_leaf(fixture.request((*events,
                event(V2LeafPhase.DESIGN, (12, "a", "b", "", passed)))))

    @pytest.mark.parametrize("outcome", [V2GateOutcome.INVALID, V2GateOutcome.ESCALATE])
    def test_mechanical_or_ambiguity_failure_restores_and_blocks(self, outcome: V2GateOutcome) -> None:
        fixture = V2LeafFixture()
        events = (*fixture.initial()[:1],
                  fixture.event(V2LeafPhase.TEST_RENDER, (2, "b", "c", "", outcome)),
                  fixture.event(V2LeafPhase.ROLLBACK, (3, "c", "a", "", V2GateOutcome.PASS)))
        state = Composition().replay_v2_leaf(fixture.request(events))[-1]
        assert state.phase == V2LeafPhase.BLOCKED and state.candidate == "a" * 64
        assert state.implementation_failures == state.test_failures == 0
