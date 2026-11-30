from pathlib import Path
from xml.etree import ElementTree

from hephaestus.configuration.engineering_limits import EngineeringLimits


class PytestRedEvidence:
    def __init__(self, limits: EngineeringLimits) -> None:
        self.limits = limits

    def inspect(self, report: Path, paths: tuple[str, ...]) -> tuple[str, ...]:
        if not report.is_file() or report.is_symlink() or report.stat().st_size > self.limits.review_chars:
            return ("Missing, oversized or nonregular pytest XML report",)
        try:
            root = ElementTree.fromstring(report.read_bytes())
        except (ElementTree.ParseError, OSError, ValueError):
            return ("Invalid pytest XML report",)
        if root.tag != "testsuites" or not root.findall("testsuite"):
            return ("Unexpected pytest XML report structure",)
        defects = []
        assertions = 0
        for suite in root.findall("testsuite"):
            cases = suite.findall("testcase")
            for key, tag in (("failures", "failure"), ("errors", "error"), ("skipped", "skipped")):
                if suite.get(key) != str(sum(len(case.findall(tag)) for case in cases)):
                    defects.append("Inconsistent pytest report count: " + key)
            if suite.get("tests") != str(len(cases)):
                defects.append("Inconsistent pytest test count")
            for case in cases:
                name = case.get("classname", "") + "::" + case.get("name", "")
                if case.findall("error"):
                    defects.append(name + ": pytest collection, setup or teardown error")
                if case.get("file") in paths and case.findall("skipped"):
                    defects.append(name + ": proposed test skipped or xfailed")
                for failure in case.findall("failure"):
                    message = failure.get("message", "")
                    if case.get("file") not in paths:
                        defects.append(name + ": failure outside new test paths")
                    elif not message.startswith(("assert ", "AssertionError")):
                        defects.append(name + ": non-assertion failure: " + message[:500])
                    else:
                        assertions += 1
        if not assertions:
            defects.append("No new behavioural assertion failure recorded")
        return tuple(defects)
