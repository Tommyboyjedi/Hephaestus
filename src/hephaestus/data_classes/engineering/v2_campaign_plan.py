from dataclasses import dataclass

from hephaestus.data_classes.engineering.v2_specification import V2Specification
from hephaestus.data_classes.engineering.v2_work_package import V2WorkPackage


@dataclass(frozen=True)
class V2CampaignPlan:
    specification: V2Specification
    packages: tuple[V2WorkPackage, ...]
