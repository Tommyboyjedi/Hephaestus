from dataclasses import dataclass

from hephaestus.data_classes.reports.evidence_context import EvidenceContext


@dataclass(frozen=True)
class BehaviourCheck:
    evidence: EvidenceContext
    diagnostic: str = ""
