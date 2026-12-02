from dataclasses import dataclass

from hephaestus.data_classes.verification.v2_quality_assessment import V2QualityAssessment
from hephaestus.data_classes.verification.v2_test_run import V2TestRun


@dataclass(frozen=True)
class V2NormalizationNeed:
    candidate: str
    policy_digest: str
    assessment: V2QualityAssessment
    original_tests: V2TestRun
    baseline_green: bool
    approval_fingerprint: str
