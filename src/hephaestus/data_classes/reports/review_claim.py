from dataclasses import dataclass

from hephaestus.enums.claim_kind import ClaimKind


@dataclass(frozen=True)
class ReviewClaim:
    finding: str
    criterion: str
    kind: ClaimKind
    subject: str
    path: str
    excerpt: str
