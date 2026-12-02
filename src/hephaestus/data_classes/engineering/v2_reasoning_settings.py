from collections.abc import Callable
from dataclasses import dataclass

from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.interfaces.engineering.v2_pi_transport_port import V2PiTransportPort
from hephaestus.interfaces.repository.journal_port import JournalPort


@dataclass(frozen=True)
class V2ReasoningSettings:
    transport: Callable[[V2Commission], str]
    journal: JournalPort
    limits: EngineeringLimits
    pi: V2PiTransportPort | None = None
