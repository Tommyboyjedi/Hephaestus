from dataclasses import dataclass

from hephaestus.interfaces.repository.journal_port import JournalPort


@dataclass(frozen=True)
class V2SpecificationRequest:
    task: str
    journal: JournalPort
