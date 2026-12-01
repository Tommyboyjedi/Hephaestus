from typing import Protocol

from hephaestus.data_classes.verification.v2_test_expectation import V2TestExpectation
from hephaestus.data_classes.verification.v2_test_run import V2TestRun
from hephaestus.data_classes.verification.v2_test_verdict import V2TestVerdict


class V2TestJudgmentPort(Protocol):
    def assess(self, run: V2TestRun, expectation: V2TestExpectation) -> V2TestVerdict: ...
