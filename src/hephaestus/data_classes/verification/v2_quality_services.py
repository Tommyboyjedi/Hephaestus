from dataclasses import dataclass

from hephaestus.interfaces.repository.inventory_port import InventoryPort
from hephaestus.interfaces.validation.quality_plan_port import QualityPlanPort
from hephaestus.interfaces.validation.repository_compliance_port import RepositoryCompliancePort
from hephaestus.interfaces.verification.verification_view_port import VerificationViewPort
from hephaestus.interfaces.verification.verifier import Verifier


@dataclass(frozen=True)
class V2QualityServices:
    inventory: InventoryPort
    quality: QualityPlanPort
    compliance: RepositoryCompliancePort
    verifier: Verifier
    views: VerificationViewPort
