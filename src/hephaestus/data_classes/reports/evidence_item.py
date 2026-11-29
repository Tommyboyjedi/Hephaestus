from dataclasses import dataclass


@dataclass(frozen=True)
class EvidenceItem:
    criterion: str
    detail: str
