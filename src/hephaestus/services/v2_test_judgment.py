from hephaestus.data_classes.verification.v2_test_expectation import V2TestExpectation
from hephaestus.data_classes.verification.v2_test_run import V2TestRun
from hephaestus.data_classes.verification.v2_test_verdict import V2TestVerdict
from hephaestus.enums.v2_gate_outcome import V2GateOutcome
from hephaestus.enums.v2_leaf_phase import V2LeafPhase


class V2TestJudgment:
    def assess(self, run: V2TestRun, expectation: V2TestExpectation) -> V2TestVerdict:
        baseline = expectation.baseline
        prior = {case.selector for case in baseline.cases}
        selected = set(expectation.selected)
        actual = {case.selector for case in run.cases}
        invalid = V2GateOutcome.INVALID
        if (baseline.code or baseline.defects or not baseline.cases
                or len(prior) != len(baseline.cases)
                or any(case.status != "pass" for case in baseline.cases)):
            return V2TestVerdict(invalid, "Baseline must be structured, nonempty and green")
        if (run.defects or not selected or len(selected) != len(expectation.selected)
                or prior & selected or actual != prior | selected or len(actual) != len(run.cases)):
            return V2TestVerdict(invalid, "Missing, unexpected or defective pytest evidence: " + "; ".join(run.defects))
        if any(case.status not in ("pass", "failure") for case in run.cases):
            return V2TestVerdict(invalid, "Unsupported pytest outcome")
        failed = {case.selector for case in run.cases if case.status == "failure"}
        if (run.code == 0) != (not failed):
            return V2TestVerdict(invalid, "Pytest exit and outcome disagree")
        if expectation.phase in (V2LeafPhase.RED, V2LeafPhase.RECHECK_RED):
            return self._red(run.code, (failed, selected, expectation.red_codes))
        if expectation.phase in (V2LeafPhase.GREEN, V2LeafPhase.RECHECK_GREEN):
            if not failed:
                return V2TestVerdict(V2GateOutcome.PASS)
            if run.code == 1 and failed <= selected:
                return V2TestVerdict(V2GateOutcome.REJECT, "Behavioural assertion failures: " + ", ".join(sorted(failed)))
        return V2TestVerdict(invalid, "Unexpected verification phase or exit")

    def _red(self, code: int, details: tuple[set[str], set[str], tuple[int, ...]]) -> V2TestVerdict:
        failed, selected, codes = details
        if not failed:
            return V2TestVerdict(V2GateOutcome.SATISFIED)
        if failed <= selected and code in codes and code == 1:
            return V2TestVerdict(V2GateOutcome.PASS)
        return V2TestVerdict(V2GateOutcome.INVALID, "Red failed outside commissioned tests or with unexpected exit")
