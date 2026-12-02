from typing import Protocol

from hephaestus.data_classes.engineering.v2_campaign_context import V2CampaignContext


class V2CampaignDeliveryPort(Protocol):
    def deliver(self, context: V2CampaignContext) -> V2CampaignContext: ...
