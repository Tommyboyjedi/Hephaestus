from dataclasses import dataclass

from hephaestus.data_classes.engineering.v2_behaviour_intent import V2BehaviourIntent


@dataclass(frozen=True)
class V2SubdivisionDecision:
    children: tuple[V2BehaviourIntent, ...]
