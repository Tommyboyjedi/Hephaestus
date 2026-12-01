from dataclasses import dataclass

from hephaestus.data_classes.engineering.v2_gate_event import V2GateEvent
from hephaestus.data_classes.engineering.v2_leaf_state import V2LeafState
from hephaestus.data_classes.engineering.v2_subdivision_seed import V2SubdivisionSeed


@dataclass(frozen=True)
class V2LeafResult:
    state: V2LeafState
    events: tuple[V2GateEvent, ...]
    verified_behaviours: tuple[str, ...] = ()
    recovery_seed: V2SubdivisionSeed | None = None
    subdivision_children: tuple[str, ...] = ()
