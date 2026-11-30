from dataclasses import dataclass

from hephaestus.data_classes.reports.feedback import Feedback
from hephaestus.data_classes.reports.test_assessment import TestAssessment


@dataclass(frozen=True)
class TestDispute:
    assessment: TestAssessment
    feedback: Feedback
    failed_selectors: tuple[str, ...]
