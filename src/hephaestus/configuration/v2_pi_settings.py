from dataclasses import dataclass
from pathlib import Path

from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.configuration.pi_config import PiConfig
from hephaestus.interfaces.repository.journal_port import JournalPort


@dataclass(frozen=True)
class V2PiSettings:
    config: PiConfig
    journal: JournalPort
    working_directory: Path
    confirmed_shared_bridge: bool
    limits: EngineeringLimits
