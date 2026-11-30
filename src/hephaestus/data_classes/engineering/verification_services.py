from dataclasses import dataclass

from hephaestus.configuration.engineering_limits import EngineeringLimits

from hephaestus.interfaces.repository.inventory_port import InventoryPort
from hephaestus.interfaces.verification.red_evidence_port import RedEvidencePort
from hephaestus.interfaces.verification.verifier import Verifier


@dataclass(frozen=True)
class VerificationServices:
    verifier: Verifier
    inventory: InventoryPort
    red_evidence: RedEvidencePort
    limits: EngineeringLimits
