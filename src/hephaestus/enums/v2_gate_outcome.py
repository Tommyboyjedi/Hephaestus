from enum import StrEnum


class V2GateOutcome(StrEnum):
    PASS = "pass"
    SATISFIED = "already_satisfied"
    REJECT = "reject"
    INVALID = "invalid"
    ESCALATE = "escalate"
