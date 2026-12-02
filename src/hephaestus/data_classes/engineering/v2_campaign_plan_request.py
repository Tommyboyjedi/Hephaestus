from dataclasses import dataclass

from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.engineering.v2_specification import V2Specification
from hephaestus.data_classes.engineering.v2_work_assignment import V2WorkAssignment
from hephaestus.data_classes.engineering.v2_work_target import V2WorkTarget


@dataclass(frozen=True)
class V2CampaignPlanRequest:
    specification: V2Specification
    policy: Policy
    targets: tuple[V2WorkTarget, ...]
    assignments: tuple[V2WorkAssignment, ...]
    all_behaviours_to_single_target: bool = False
