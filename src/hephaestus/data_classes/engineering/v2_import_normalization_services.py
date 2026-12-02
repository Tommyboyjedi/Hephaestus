from dataclasses import dataclass

from hephaestus.interfaces.engineering.v2_artifact_writer_port import V2ArtifactWriterPort
from hephaestus.interfaces.repository.inventory_port import InventoryPort
from hephaestus.interfaces.validation.quality_plan_port import QualityPlanPort
from hephaestus.interfaces.verification.verification_view_port import VerificationViewPort
from hephaestus.interfaces.verification.verifier import Verifier


@dataclass(frozen=True)
class V2ImportNormalizationServices:
    inventory: InventoryPort
    writer: V2ArtifactWriterPort
    quality: QualityPlanPort
    verifier: Verifier
    views: VerificationViewPort
