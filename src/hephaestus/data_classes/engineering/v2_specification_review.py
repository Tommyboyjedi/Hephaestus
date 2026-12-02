from dataclasses import dataclass


@dataclass(frozen=True)
class V2SpecificationReview:
    complete: bool
    faithful: bool
    minimal: bool
    reason: str
