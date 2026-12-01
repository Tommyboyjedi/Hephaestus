from hephaestus.data_classes.engineering.v2_gate_event import V2GateEvent
from hephaestus.data_classes.engineering.v2_leaf_replay_request import V2LeafReplayRequest
from hephaestus.enums.v2_gate_outcome import V2GateOutcome
from hephaestus.enums.v2_leaf_phase import V2LeafPhase


class V2LeafFixture:
    def event(self, phase: V2LeafPhase, values: tuple[int, str, str, str, V2GateOutcome]) -> V2GateEvent:
        sequence, before, after, tests, outcome = values
        return V2GateEvent(sequence, phase, outcome, before * 64, after * 64,
                           f"journal-{sequence}", tests * 64, "observed defect" if outcome not in
                           (V2GateOutcome.PASS, V2GateOutcome.SATISFIED) else "")

    def initial(self, satisfied: bool = False) -> tuple[V2GateEvent, ...]:
        event = self.event
        passed = V2GateOutcome.PASS
        return (
            event(V2LeafPhase.DESIGN, (1, "a", "b", "", passed)),
            event(V2LeafPhase.TEST_RENDER, (2, "b", "c", "d", passed)),
            event(V2LeafPhase.RED, (3, "c", "c", "d", V2GateOutcome.SATISFIED if satisfied else passed)),
            event(V2LeafPhase.ORACLE, (4, "c", "c", "d", passed)),
            event(V2LeafPhase.TEST_COMPLIANCE, (5, "c", "c", "d", passed)),
        )

    def request(self, events: tuple[V2GateEvent, ...]) -> V2LeafReplayRequest:
        return V2LeafReplayRequest("BH-001", "a" * 64, events)
