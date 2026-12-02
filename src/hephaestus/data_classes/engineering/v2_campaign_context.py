from dataclasses import dataclass

from hephaestus.data_classes.engineering.v2_campaign_plan import V2CampaignPlan
from hephaestus.data_classes.engineering.v2_campaign_request import V2CampaignRequest
from hephaestus.data_classes.engineering.v2_leaf_result import V2LeafResult
from hephaestus.data_classes.repository.manifest import Manifest


@dataclass(frozen=True)
class V2CampaignContext:
    request: V2CampaignRequest
    plan: V2CampaignPlan
    current: Manifest
    original_baseline: Manifest
    packages: tuple[V2LeafResult, ...] = ()
    quality_evidence: tuple[str, ...] = ()
