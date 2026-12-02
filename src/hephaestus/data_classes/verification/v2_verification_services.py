from dataclasses import dataclass

from hephaestus.interfaces.repository.inventory_port import InventoryPort
from hephaestus.interfaces.verification.v2_pytest_report_port import V2PytestReportPort
from hephaestus.interfaces.verification.verification_view_port import VerificationViewPort
from hephaestus.interfaces.verification.verifier import Verifier


@dataclass(frozen=True)
class V2VerificationServices:
    verifier: Verifier
    inventory: InventoryPort
    reports: V2PytestReportPort
    views: VerificationViewPort
