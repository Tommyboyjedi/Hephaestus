from typing import Protocol

from hephaestus.data_classes.engineering.v2_campaign_request import V2CampaignRequest
from hephaestus.data_classes.engineering.v2_normalization_need import V2NormalizationNeed
from hephaestus.data_classes.verification.v2_quality_assessment import V2QualityAssessment


class V2NormalizationIntakePort(Protocol):
    def assess(self, request: V2CampaignRequest, quality: V2QualityAssessment) -> V2NormalizationNeed: ...
