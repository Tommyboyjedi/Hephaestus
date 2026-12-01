from dataclasses import dataclass

from hephaestus.enums.v2_gate_outcome import V2GateOutcome
from hephaestus.enums.v2_leaf_phase import V2LeafPhase


@dataclass(frozen=True)
class V2GateEvent:
    """Trusted controller observation; never a model wire response."""

    sequence: int
    phase: V2LeafPhase
    outcome: V2GateOutcome
    before: str
    after: str
    evidence: str
    test_manifest: str = ""
    diagnostic: str = ""
