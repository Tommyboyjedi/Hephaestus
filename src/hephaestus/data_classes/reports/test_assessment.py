from dataclasses import dataclass


@dataclass(frozen=True)
class TestAssessment:
    verdict: str
    findings: tuple[str, ...]
    evidence: str
