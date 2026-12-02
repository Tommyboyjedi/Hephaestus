from dataclasses import dataclass


@dataclass(frozen=True)
class V2QualityAssessment:
    findings: tuple[str, ...]
    evidence: tuple[str, ...]
