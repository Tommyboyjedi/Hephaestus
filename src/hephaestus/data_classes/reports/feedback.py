from dataclasses import dataclass

from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.test_assessment import TestAssessment


@dataclass(frozen=True)
class Feedback:
    message: str
    verification_codes: tuple[int, ...] = ()
    test_assessment: TestAssessment | None = None
    review: Review | None = None
    logs: tuple[str, ...] = ()
    candidate_digest: str = ""
