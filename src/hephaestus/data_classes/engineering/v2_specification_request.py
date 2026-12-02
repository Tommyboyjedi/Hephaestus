from dataclasses import dataclass, field

from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.interfaces.repository.journal_port import JournalPort


@dataclass(frozen=True)
class V2SpecificationRequest:
    task: str
    journal: JournalPort
    limits: EngineeringLimits = field(default_factory=EngineeringLimits)
