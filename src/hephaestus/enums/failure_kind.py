from enum import StrEnum


class FailureKind(StrEnum):
    EXECUTION = "execution"
    REPORT = "invalid_report"
    MECHANICAL = "mechanical_submission"
    FACT = "invalid_fact"
    TEST_ARTIFACT = "invalid_test_artifact"
    DESIGN_ARTIFACT = "invalid_design_artifact"
    IMPLEMENTATION = "invalid_implementation"
    AUTHORITY = "authority"
    INTEGRITY = "integrity"
    AUDIT_DISPUTE = "audit_dispute"
    BUDGET = "budget_exhausted"
