from typing import Protocol

from hephaestus.data_classes.engineering.v2_gate_event import V2GateEvent
from hephaestus.data_classes.engineering.v2_leaf_state import V2LeafState


class V2LeafRecoveryPort(Protocol):
    def reject(self, state: V2LeafState, event: V2GateEvent) -> V2LeafState: ...
    def restore(self, state: V2LeafState, event: V2GateEvent) -> V2LeafState: ...
