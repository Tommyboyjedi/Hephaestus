from dataclasses import dataclass


@dataclass(frozen=True)
class V2ObligationReview:
    id: str
    satisfied: bool
    evidence: tuple[str, ...]
    reason: str
