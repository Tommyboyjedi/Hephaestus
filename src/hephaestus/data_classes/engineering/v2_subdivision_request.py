from dataclasses import dataclass

from hephaestus.data_classes.engineering.v2_grounded_behaviour import V2GroundedBehaviour
from hephaestus.data_classes.engineering.v2_leaf_request import V2LeafRequest
from hephaestus.data_classes.engineering.v2_leaf_result import V2LeafResult


@dataclass(frozen=True)
class V2SubdivisionRequest:
    leaf: V2LeafRequest
    parent: V2GroundedBehaviour
    failed: V2LeafResult
