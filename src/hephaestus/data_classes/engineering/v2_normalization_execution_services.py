from dataclasses import dataclass

from hephaestus.interfaces.engineering.v2_normalization_repair_port import (
    V2NormalizationRepairPort,
)
from hephaestus.interfaces.engineering.v2_reasoning_port import V2ReasoningPort
from hephaestus.interfaces.repository.checkpoint_port import CheckpointPort
from hephaestus.interfaces.repository.inventory_port import InventoryPort
from hephaestus.interfaces.verification.v2_quality_port import V2QualityPort
from hephaestus.interfaces.verification.v2_verification_port import V2VerificationPort


@dataclass(frozen=True)
class V2NormalizationExecutionServices:
    inventory: InventoryPort
    checkpoints: CheckpointPort
    repair: V2NormalizationRepairPort
    verification: V2VerificationPort
    quality: V2QualityPort
    reasoning: V2ReasoningPort
