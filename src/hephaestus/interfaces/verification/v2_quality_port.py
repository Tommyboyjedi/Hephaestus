from typing import Protocol

from hephaestus.data_classes.engineering.v2_campaign_request import V2CampaignRequest
from hephaestus.data_classes.repository.manifest import Manifest
from hephaestus.data_classes.verification.v2_quality_assessment import V2QualityAssessment


class V2QualityPort(Protocol):
    def verify(self, request: V2CampaignRequest, expected: Manifest) -> V2QualityAssessment: ...
