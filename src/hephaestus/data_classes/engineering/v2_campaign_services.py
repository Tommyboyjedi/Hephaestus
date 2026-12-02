from dataclasses import dataclass

from hephaestus.interfaces.engineering.v2_campaign_acceptance_port import V2CampaignAcceptancePort
from hephaestus.interfaces.engineering.v2_campaign_delivery_port import V2CampaignDeliveryPort
from hephaestus.interfaces.engineering.v2_campaign_planner_port import V2CampaignPlannerPort
from hephaestus.interfaces.engineering.v2_normalization_execution_port import (
    V2NormalizationExecutionPort,
)
from hephaestus.interfaces.engineering.v2_normalization_intake_port import (
    V2NormalizationIntakePort,
)
from hephaestus.interfaces.engineering.v2_specificator_port import V2SpecificatorPort
from hephaestus.interfaces.repository.checkpoint_port import CheckpointPort
from hephaestus.interfaces.repository.inventory_port import InventoryPort
from hephaestus.interfaces.verification.v2_quality_port import V2QualityPort


@dataclass(frozen=True)
class V2CampaignServices:
    inventory: InventoryPort
    checkpoints: CheckpointPort
    specificator: V2SpecificatorPort
    planner: V2CampaignPlannerPort
    delivery: V2CampaignDeliveryPort
    quality: V2QualityPort
    acceptance: V2CampaignAcceptancePort
    normalization: V2NormalizationIntakePort
    normalization_execution: V2NormalizationExecutionPort
