from typing import Protocol

from hephaestus.data_classes.engineering.v2_campaign_request import V2CampaignRequest
from hephaestus.data_classes.engineering.v2_normalization_need import V2NormalizationNeed
from hephaestus.data_classes.repository.manifest import Manifest


class V2NormalizationExecutionPort(Protocol):
    def normalize(self, request: V2CampaignRequest, fresh: V2NormalizationNeed) -> Manifest: ...
