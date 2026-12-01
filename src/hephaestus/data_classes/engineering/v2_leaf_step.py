from dataclasses import dataclass

from hephaestus.data_classes.engineering.v2_leaf_context import V2LeafContext
from hephaestus.enums.v2_gate_outcome import V2GateOutcome


@dataclass(frozen=True)
class V2LeafStep:
    context: V2LeafContext
    outcome: V2GateOutcome
    diagnostic: str = ""
    evidence: str = ""
