from typing import Protocol

from hephaestus.data_classes.engineering.v2_campaign_review import V2CampaignReview
from hephaestus.data_classes.engineering.v2_specification_decision import V2SpecificationDecision


class V2RequirementCodecPort(Protocol):
    def specification(self, value: object) -> V2SpecificationDecision: ...
    def campaign_review(self, value: object) -> V2CampaignReview: ...
