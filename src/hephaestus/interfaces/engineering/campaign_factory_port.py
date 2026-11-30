from typing import Protocol

from hephaestus.interfaces.engineering.campaign_port import CampaignPort


class CampaignFactoryPort(Protocol):
    def build(self, regression: bool) -> CampaignPort: ...
