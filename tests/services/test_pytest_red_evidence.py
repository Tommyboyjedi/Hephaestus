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
