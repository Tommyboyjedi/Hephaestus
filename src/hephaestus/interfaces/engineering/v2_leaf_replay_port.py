from typing import Protocol

from hephaestus.data_classes.engineering.v2_leaf_replay_request import V2LeafReplayRequest
from hephaestus.data_classes.engineering.v2_leaf_state import V2LeafState


class V2LeafReplayPort(Protocol):
    def replay(self, request: V2LeafReplayRequest) -> tuple[V2LeafState, ...]: ...
