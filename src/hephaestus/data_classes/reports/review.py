from dataclasses import dataclass

from hephaestus.data_classes.reports.behaviour_trace import BehaviourTrace

from hephaestus.data_classes.reports.evidence_item import EvidenceItem
from hephaestus.data_classes.reports.review_claim import ReviewClaim
from hephaestus.data_classes.reports.solid_assessment import SolidAssessment


@dataclass(frozen=True)
class Review:
    verdict: str
    findings: tuple[str, ...]
    solid: SolidAssessment
    polymorphism: bool
    test_adequacy: bool
    engineering_compliant: bool
    evidence: tuple[EvidenceItem, ...]
    claims: tuple[ReviewClaim, ...] = ()
    trace: tuple[BehaviourTrace, ...] = ()
