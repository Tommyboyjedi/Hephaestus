from typing import Protocol

from hephaestus.data_classes.engineering.v2_campaign_request import V2CampaignRequest
from hephaestus.data_classes.engineering.v2_campaign_result import V2CampaignResult


class V2CampaignPort(Protocol):
    def run(self, request: V2CampaignRequest) -> V2CampaignResult: ...
