from enum import StrEnum


class FailureKind(StrEnum):
    EXECUTION = "execution"
    REPORT = "invalid_report"
    FACT = "invalid_fact"
    AUTHORITY = "authority"
    INTEGRITY = "integrity"
    BUDGET = "budget_exhausted"
