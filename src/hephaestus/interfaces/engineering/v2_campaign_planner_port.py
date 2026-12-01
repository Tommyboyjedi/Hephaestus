from typing import Protocol

from hephaestus.data_classes.engineering.v2_campaign_plan import V2CampaignPlan
from hephaestus.data_classes.engineering.v2_campaign_plan_request import V2CampaignPlanRequest


class V2CampaignPlannerPort(Protocol):
    def plan(self, request: V2CampaignPlanRequest) -> V2CampaignPlan: ...
