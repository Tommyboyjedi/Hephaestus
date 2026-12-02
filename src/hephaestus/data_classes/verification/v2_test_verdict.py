from dataclasses import dataclass

from hephaestus.enums.v2_gate_outcome import V2GateOutcome


@dataclass(frozen=True)
class V2TestVerdict:
    outcome: V2GateOutcome
    diagnostic: str = ""
