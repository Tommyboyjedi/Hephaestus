from dataclasses import dataclass

from hephaestus.data_classes.verification.v2_test_case_evidence import V2TestCaseEvidence


@dataclass(frozen=True)
class V2TestRun:
    code: int
    cases: tuple[V2TestCaseEvidence, ...]
    defects: tuple[str, ...] = ()
    evidence: str = ""
