from dataclasses import dataclass

from hephaestus.data_classes.verification.red_assessment import RedAssessment


@dataclass(frozen=True)
class RedGateEvidence:
    assessment: RedAssessment
    expected_codes: tuple[int, ...]
    accepted: bool
