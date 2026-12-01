import re

from hephaestus.data_classes.engineering.v2_leaf_replay_request import V2LeafReplayRequest
from hephaestus.data_classes.engineering.v2_leaf_state import V2LeafState
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.v2_leaf_transition_port import V2LeafTransitionPort


class V2LeafReplay:
    def __init__(self, transition: V2LeafTransitionPort) -> None:
        self.transition = transition

    def replay(self, request: V2LeafReplayRequest) -> tuple[V2LeafState, ...]:
        if (not request.behaviour_id.strip() or not re.fullmatch(r"[a-f0-9]{64}", request.baseline_manifest)
                or request.policy.test_failures != 2 or request.policy.implementation_failures != 2
                or not 1 <= request.policy.events <= 128 or len(request.events) > request.policy.events):
            raise EngineeringError("Invalid V2 leaf identity or bounded recovery policy")
        states = [V2LeafState(request.behaviour_id, request.baseline_manifest, request.baseline_manifest)]
        for event in request.events:
            states.append(self.transition.advance(states[-1], event))
        return tuple(states)
