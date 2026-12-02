from enum import StrEnum


class V2LeafPhase(StrEnum):
    DESIGN = "design"
    TEST_RENDER = "test_render"
    RED = "red"
    ORACLE = "oracle"
    TEST_COMPLIANCE = "test_compliance"
    RECHECK_RED = "recheck_red"
    RECHECK_ORACLE = "recheck_oracle"
    IMPLEMENTATION = "implementation"
    GREEN = "green"
    SOURCE_COMPLIANCE = "source_compliance"
    RECHECK_GREEN = "recheck_green"
    FINAL_REVIEW = "final_review"
    ROLLBACK = "rollback"
    VERIFIED = "leaf_verified"
    BLOCKED = "blocked"
    SUBDIVISION_REQUIRED = "subdivision_required"
