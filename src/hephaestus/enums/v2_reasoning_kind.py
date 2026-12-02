from enum import StrEnum


class V2ReasoningKind(StrEnum):
    SPECIFICATION = "specification"
    SPECIFICATION_REVIEW = "specification_review"
    DESIGN = "design"
    COMPOSITION_DESIGN = "composition_design"
    TESTS = "tests"
    IMPLEMENTATION = "implementation"
    ORACLE = "oracle"
    FINAL_REVIEW = "final_review"
    CAMPAIGN_REVIEW = "campaign_review"
    SOURCE_REFACTOR = "source_refactor"
    NORMALIZATION_REPAIR = "normalization_repair"
    NORMALIZATION_REVIEW = "normalization_review"
    TEST_REFACTOR = "test_refactor"
    SUBDIVISION = "subdivision"
    SUBDIVISION_REVIEW = "subdivision_review"
