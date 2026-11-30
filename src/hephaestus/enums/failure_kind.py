from enum import StrEnum


class FailureKind(StrEnum):
    EXECUTION = "execution"
    REPORT = "invalid_report"
    FACT = "invalid_fact"
    TEST_ARTIFACT = "invalid_test_artifact"
    AUTHORITY = "authority"
    INTEGRITY = "integrity"
    AUDIT_DISPUTE = "audit_dispute"
    BUDGET = "budget_exhausted"
