from dataclasses import dataclass

from hephaestus.data_classes.reports.source_citation import SourceCitation


@dataclass(frozen=True)
class IntakeChallenge:
    assessment: str
    reason: str
    citations: tuple[SourceCitation, ...]
