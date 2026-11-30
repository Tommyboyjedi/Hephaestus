from pathlib import Path

import pytest

from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.services.pytest_red_evidence import PytestRedEvidence


class TestPytestRedEvidence:
    @pytest.mark.parametrize(("report", "diagnostic"), [
        ("broken", "Invalid pytest XML"),
        ("<other/>", "Unexpected pytest XML"),
        (('<testsuites><testsuite tests="2" failures="1" errors="0" skipped="0"/>'
         '</testsuites>'), "Inconsistent pytest report count"),
        (('<testsuites><testsuite tests="1" failures="1" errors="0" skipped="0">'
         '<testcase file="tests/old.py"><failure message="assert False"/></testcase>'
         '</testsuite></testsuites>'), "failure outside new test paths"),
        (('<testsuites><testsuite tests="1" failures="1" errors="0" skipped="0">'
         '<testcase file="tests/new.py"><failure message="ImportError: missing"/></testcase>'
         '</testsuite></testsuites>'), "non-assertion failure"),
        (('<testsuites><testsuite tests="1" failures="0" errors="0" skipped="1">'
         '<testcase file="tests/new.py"><skipped/></testcase>'
         '</testsuite></testsuites>'), "proposed test skipped or xfailed"),
        (('<testsuites><testsuite tests="1" failures="0" errors="1" skipped="0">'
         '<testcase file="tests/new.py"><error/></testcase>'
         '</testsuite></testsuites>'), "collection, setup or teardown error"),
        (('<testsuites><testsuite tests="1" failures="1" errors="0" skipped="0">'
         '<testcase file="tests/new.py"><failure message="AssertionError: expected"/></testcase>'
         '</testsuite></testsuites>'), ""),
    ])
    def test_structured_evidence(self, tmp_path: Path, report: str, diagnostic: str) -> None:
        path = tmp_path / "report.xml"
        path.write_text(report)
        defects = PytestRedEvidence(EngineeringLimits()).inspect(path, ("tests/new.py",))
        if diagnostic:
            assert any(diagnostic in message for message in defects)
        else:
            assert not defects

    def test_missing_and_oversized_reports(self, tmp_path: Path) -> None:
        path = tmp_path / "report.xml"
        verifier = PytestRedEvidence(EngineeringLimits(review_chars=10))
        assert verifier.inspect(path, ())
        path.write_text("x" * 11)
        assert verifier.inspect(path, ())

    @pytest.mark.parametrize(("code", "failed", "selector", "diagnostic"), [
        (0, False, "test_new", ""),
        (1, True, "test_new", ""),
        (0, True, "test_new", "contradicts assertion failures"),
        (1, False, "test_new", "No new behavioural assertion failure"),
        (1, True, "test_old", "failure outside new test paths"),
        (0, False, "test_missing", "Not every commissioned test method"),
    ])
    def test_focused_exit_and_method_consistency(self, tmp_path: Path, code: int, failed: bool,
                                                 selector: str, diagnostic: str) -> None:
        path = tmp_path / "report.xml"
        failure = '<failure message="assert False"/>' if failed else ""
        path.write_text(
            f'<testsuites><testsuite tests="1" failures="{int(failed)}" errors="0" skipped="0">'
            '<testcase file="tests/new.py" classname="tests.new.TestValue" name="test_new">'
            f'{failure}</testcase></testsuite></testsuites>')
        defects = PytestRedEvidence(EngineeringLimits()).inspect_focused(
            path, (("tests/new.py::TestValue::" + selector,), True, code))
        if diagnostic:
            assert any(diagnostic in message for message in defects)
        else:
            assert not defects

    def test_accumulated_green_rejects_skipped_earlier_method(self, tmp_path: Path) -> None:
        path = tmp_path / "report.xml"
        path.write_text(
            '<testsuites><testsuite tests="2" failures="0" errors="0" skipped="1">'
            '<testcase file="tests/new.py" classname="tests.new.TestValue" name="test_prior"><skipped/></testcase>'
            '<testcase file="tests/new.py" classname="tests.new.TestValue" name="test_current"/>'
            '</testsuite></testsuites>')
        verifier = PytestRedEvidence(EngineeringLimits())
        current = "tests/new.py::TestValue::test_current"
        previous = "tests/new.py::TestValue::test_prior"
        assert not verifier.inspect_focused(path, ((current,), True, 0))
        assert any("skipped" in defect for defect in verifier.inspect_focused(path, ((current, previous), True, 0)))
