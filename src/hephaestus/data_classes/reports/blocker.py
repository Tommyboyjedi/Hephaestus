from dataclasses import dataclass

from hephaestus.data_classes.reports.feedback import Feedback
from hephaestus.data_classes.reports.recovery_diagnosis import RecoveryDiagnosis
from hephaestus.data_classes.reports.review import Review


@dataclass(frozen=True)
class Blocker:
    source: str
    reason: str
    review: Review | None = None
    feedback: Feedback | None = None
    diagnosis: RecoveryDiagnosis | None = None
