from enum import StrEnum


class V2ReasoningKind(StrEnum):
    DESIGN = "design"
    TESTS = "tests"
    IMPLEMENTATION = "implementation"
    ORACLE = "oracle"
    FINAL_REVIEW = "final_review"
