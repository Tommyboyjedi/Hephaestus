from dataclasses import replace

import pytest

from hephaestus.data_classes.verification.v2_test_case_evidence import V2TestCaseEvidence
from hephaestus.data_classes.verification.v2_test_expectation import V2TestExpectation
from hephaestus.data_classes.verification.v2_test_run import V2TestRun
from hephaestus.enums.v2_gate_outcome import V2GateOutcome
from hephaestus.enums.v2_leaf_phase import V2LeafPhase
from hephaestus.factories.composition import Composition


class TestV2TestJudgment:
    @pytest.mark.parametrize(("phase", "code", "status", "expected"), [
        (V2LeafPhase.RED, 1, "failure", V2GateOutcome.PASS),
        (V2LeafPhase.RED, 0, "pass", V2GateOutcome.SATISFIED),
        (V2LeafPhase.GREEN, 0, "pass", V2GateOutcome.PASS),
        (V2LeafPhase.GREEN, 1, "failure", V2GateOutcome.REJECT),
        (V2LeafPhase.GREEN, 1, "error", V2GateOutcome.INVALID),
        (V2LeafPhase.RED, 0, "skipped", V2GateOutcome.INVALID),
        (V2LeafPhase.RED, 0, "failure", V2GateOutcome.INVALID),
        (V2LeafPhase.RED, 2, "failure", V2GateOutcome.INVALID),
    ])
    def test_phase_specific_classification(self, phase: V2LeafPhase, code: int,
                                           status: str, expected: V2GateOutcome) -> None:
        original = V2TestCaseEvidence("old", "pass")
        baseline = V2TestRun(0, (original,))
        run = V2TestRun(code, (original, V2TestCaseEvidence("new", status)))
        verdict = Composition().assess_v2_tests(run, V2TestExpectation(phase, baseline, ("new",), (1,)))
        assert verdict.outcome == expected

    @pytest.mark.parametrize("defect", ["missing", "extra", "duplicate", "baseline", "overlap", "red_regression"])
    def test_incomplete_or_regressing_evidence_is_invalid(self, defect: str) -> None:
        old, new = V2TestCaseEvidence("old", "pass"), V2TestCaseEvidence("new", "failure")
        run = V2TestRun(1, (old, new))
        expectation = V2TestExpectation(V2LeafPhase.RED, V2TestRun(0, (old,)), ("new",), (1,))
        if defect == "baseline":
            expectation = replace(expectation, baseline=V2TestRun(1, (old,)))
        elif defect == "overlap":
            expectation = replace(expectation, selected=("old", "new"))
        else:
            cases = {
                "missing": (new,), "extra": (old, new, V2TestCaseEvidence("extra", "pass")),
                "duplicate": (old, new, new), "red_regression": (replace(old, status="failure"), new),
            }
            run = replace(run, cases=cases[defect])
        assert Composition().assess_v2_tests(run, expectation).outcome == V2GateOutcome.INVALID

    def test_green_original_regression_cannot_trigger_behavioural_recovery(self) -> None:
        old, new = V2TestCaseEvidence("old", "pass"), V2TestCaseEvidence("new", "failure")
        baseline = V2TestRun(0, (old,))
        run = V2TestRun(1, (replace(old, status="failure"), new))
        expectation = V2TestExpectation(V2LeafPhase.GREEN, baseline, ("new",), (1,))
        assert Composition().assess_v2_tests(run, expectation).outcome == V2GateOutcome.INVALID
