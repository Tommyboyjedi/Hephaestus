from typing import Protocol

from hephaestus.data_classes.engineering.v2_campaign_request import V2CampaignRequest
from hephaestus.data_classes.engineering.v2_campaign_result import V2CampaignResult
from hephaestus.data_classes.engineering.v2_leaf_inputs import V2LeafInputs


class V2CampaignFactoryPort(Protocol):
    def run(self, request: V2CampaignRequest, inputs: V2LeafInputs) -> V2CampaignResult: ...
