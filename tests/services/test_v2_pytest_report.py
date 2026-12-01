from pathlib import Path

import pytest

from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.services.v2_pytest_report import V2PytestReport


class TestV2PytestReport:
    @pytest.mark.parametrize(("xml", "code", "diagnostic"), [
        ("broken", 1, "Invalid pytest XML"),
        ("<other/>", 1, "Unexpected pytest XML"),
        ("<!DOCTYPE x><testsuites/>", 1, "DTD and entity"),
        (('<testsuites><testsuite tests="2" errors="0" failures="0" skipped="0"/>'
         '</testsuites>'), 0, "Inconsistent pytest count"),
        (('<testsuites><testsuite tests="1" errors="0" failures="0" skipped="0">'
         '<testcase name="test_x"/></testsuite></testsuites>'), 0, "non-assertion"),
        (('<testsuites><testsuite tests="1" errors="0" failures="0" skipped="1">'
         '<testcase file="tests/test_x.py" classname="TestX" name="test_x"><skipped/>'
         '</testcase></testsuite></testsuites>'), 0, "skip"),
        (('<testsuites><testsuite tests="1" errors="0" failures="1" skipped="0">'
         '<testcase file="tests/test_x.py" classname="TestX" name="test_x">'
         '<failure message="ImportError: missing"/></testcase></testsuite></testsuites>'), 1, "non-assertion"),
        (('<testsuites><testsuite tests="1" errors="1" failures="0" skipped="0">'
         '<testcase file="tests/test_x.py" classname="TestX" name="test_x"><error/>'
         '</testcase></testsuite></testsuites>'), 2, "error"),
        (('<testsuites><testsuite tests="1" errors="0" failures="1" skipped="0">'
         '<testcase file="tests/test_x.py" classname="TestX" name="test_x">'
         '<failure message="assert False"/></testcase></testsuite></testsuites>'), 0, "contradicts"),
    ])
    def test_invalid_reports(self, tmp_path: Path, xml: str, code: int, diagnostic: str) -> None:
        report = tmp_path / "report.xml"
        report.write_text(xml)
        run = V2PytestReport(EngineeringLimits()).read(report, code)
        assert any(diagnostic in item for item in run.defects)

    def test_missing_oversized_and_duplicate_reports(self, tmp_path: Path) -> None:
        report = tmp_path / "report.xml"
        parser = V2PytestReport(EngineeringLimits(review_chars=100))
        assert parser.read(report, 0).defects
        report.write_text("x" * 101)
        assert parser.read(report, 0).defects
        case = '<testcase file="tests/test_x.py" classname="TestX" name="test_x"/>'
        report.write_text('<testsuites><testsuite tests="2" errors="0" failures="0" skipped="0">'
                          + case * 2 + '</testsuite></testsuites>')
        run = V2PytestReport(EngineeringLimits()).read(report, 0)
        assert "Empty or duplicate pytest identities" in run.defects
