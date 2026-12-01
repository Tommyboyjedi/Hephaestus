from dataclasses import dataclass

from hephaestus.data_classes.engineering.v2_gate_event import V2GateEvent
from hephaestus.data_classes.engineering.v2_leaf_state import V2LeafState


@dataclass(frozen=True)
class V2LeafResult:
    state: V2LeafState
    events: tuple[V2GateEvent, ...]
    verified_behaviours: tuple[str, ...] = ()
