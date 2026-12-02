from dataclasses import dataclass

from hephaestus.data_classes.engineering.v2_grounded_behaviour import V2GroundedBehaviour
from hephaestus.data_classes.engineering.v2_work_target import V2WorkTarget


@dataclass(frozen=True)
class V2WorkPackage:
    id: str
    target: V2WorkTarget
    behaviours: tuple[V2GroundedBehaviour, ...]
