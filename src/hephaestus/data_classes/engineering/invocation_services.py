from dataclasses import dataclass

from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.interfaces.engineering.prompt_port import PromptPort
from hephaestus.interfaces.repository.inventory_port import InventoryPort
from hephaestus.interfaces.verification.report_codec_port import ReportCodecPort


@dataclass(frozen=True)
class InvocationServices:
    inventory: InventoryPort
    prompts: PromptPort
    codec: ReportCodecPort
    limits: EngineeringLimits
