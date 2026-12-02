from dataclasses import dataclass

from hephaestus.interfaces.repository.inventory_port import InventoryPort
from hephaestus.interfaces.validation.quality_plan_port import QualityPlanPort
from hephaestus.interfaces.verification.v2_diagnostic_reader_port import V2DiagnosticReaderPort
from hephaestus.interfaces.verification.verification_view_port import VerificationViewPort
from hephaestus.interfaces.verification.verifier import Verifier


@dataclass(frozen=True)
class V2StaticCheckServices:
    inventory: InventoryPort
    quality: QualityPlanPort
    verifier: Verifier
    reader: V2DiagnosticReaderPort
    views: VerificationViewPort
