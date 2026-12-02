from dataclasses import dataclass

from hephaestus.data_classes.engineering.v2_grounded_behaviour import V2GroundedBehaviour
from hephaestus.data_classes.engineering.v2_grounded_obligation import V2GroundedObligation
from hephaestus.data_classes.engineering.v2_requirement_span import V2RequirementSpan


@dataclass(frozen=True)
class V2Specification:
    task_digest: str
    spans: tuple[V2RequirementSpan, ...]
    behaviours: tuple[V2GroundedBehaviour, ...]
    constraints: tuple[V2GroundedObligation, ...]
    context: tuple[str, ...]
