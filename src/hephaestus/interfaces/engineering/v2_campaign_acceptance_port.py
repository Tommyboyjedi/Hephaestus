from typing import Protocol

from hephaestus.data_classes.engineering.v2_campaign_context import V2CampaignContext


class V2CampaignAcceptancePort(Protocol):
    def assess(self, context: V2CampaignContext) -> str: ...
