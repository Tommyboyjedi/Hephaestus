from dataclasses import dataclass


@dataclass(frozen=True)
class RecoveryDiagnosis:
    owner: str
    reason: str
    evidence: tuple[str, ...]
    recommendation: str
