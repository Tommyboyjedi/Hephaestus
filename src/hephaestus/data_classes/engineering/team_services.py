from dataclasses import dataclass

from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.interfaces.engineering.prompt_port import PromptPort
from hephaestus.interfaces.engineering.role_authority_port import RoleAuthorityPort
from hephaestus.interfaces.engineering.role_reports_port import RoleReportsPort
from hephaestus.interfaces.repository.inventory_port import InventoryPort
from hephaestus.interfaces.verification.report_codec_port import ReportCodecPort
from hephaestus.interfaces.verification.verifier import Verifier


@dataclass(frozen=True)
class TeamServices:
    verifier: Verifier
    reports: RoleReportsPort
    authority: RoleAuthorityPort
    inventory: InventoryPort
    prompts: PromptPort
    codec: ReportCodecPort
    limits: EngineeringLimits
