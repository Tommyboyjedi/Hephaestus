from pathlib import Path
from xml.etree import ElementTree

from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.data_classes.verification.v2_test_case_evidence import V2TestCaseEvidence
from hephaestus.data_classes.verification.v2_test_run import V2TestRun


class V2PytestReport:
    def __init__(self, limits: EngineeringLimits) -> None:
        self.limits = limits

    def read(self, report: Path, code: int) -> V2TestRun:
        try:
            if (not report.is_file() or report.is_symlink()
                    or report.stat().st_size > self.limits.review_chars):
                return V2TestRun(code, (), ("Missing, oversized or nonregular pytest XML report",))
            data = report.read_bytes()
            if b"<!DOCTYPE" in data.upper() or b"<!ENTITY" in data.upper():
                return V2TestRun(code, (), ("DTD and entity declarations are forbidden",))
            root = ElementTree.fromstring(data)
        except (ElementTree.ParseError, OSError, ValueError):
            return V2TestRun(code, (), ("Invalid pytest XML report",))
        if root.tag != "testsuites" or not root.findall("testsuite"):
            return V2TestRun(code, (), ("Unexpected pytest XML structure",))
        cases: list[V2TestCaseEvidence] = []
        defects: list[str] = []
        for suite in root.findall("testsuite"):
            defects.extend(self._counts(suite))
            cases.extend(self._case(case) for case in suite.findall("testcase"))
        identities = [case.selector for case in cases]
        if not identities or len(identities) != len(set(identities)):
            defects.append("Empty or duplicate pytest identities")
        if any(case.status in ("error", "skipped", "invalid") for case in cases):
            defects.append("Pytest reported error, skip or non-assertion failure")
        assertions = any(case.status == "failure" for case in cases)
        if (code == 0 and assertions) or (code != 0 and not assertions):
            defects.append("Pytest exit contradicts assertion outcomes")
        return V2TestRun(code, tuple(sorted(cases, key=lambda case: case.selector)), tuple(defects))

    def _counts(self, suite: ElementTree.Element) -> tuple[str, ...]:
        cases = suite.findall("testcase")
        expected = (("tests", len(cases)), ("errors", sum(len(case.findall("error")) for case in cases)),
                    ("skipped", sum(len(case.findall("skipped")) for case in cases)),
                    ("failures", sum(len(case.findall("failure")) for case in cases)))
        return tuple("Inconsistent pytest count: " + key for key, count in expected
                     if suite.get(key) != str(count))

    def _case(self, case: ElementTree.Element) -> V2TestCaseEvidence:
        filename = case.get("file", "")
        class_name = case.get("classname", "").rsplit(".", 1)[-1]
        method = case.get("name", "")
        selector = filename + "::" + class_name + "::" + method
        if not filename or not class_name or not method:
            return V2TestCaseEvidence(selector, "invalid", "Incomplete pytest identity")
        children = tuple(node for node in case if node.tag in ("error", "failure", "skipped"))
        if not children:
            return V2TestCaseEvidence(selector, "pass")
        if len(children) != 1:
            return V2TestCaseEvidence(selector, "invalid", "Multiple pytest outcomes")
        node = children[0]
        message = node.get("message", "")[:500]
        status = node.tag
        if status == "failure" and not message.startswith(("assert ", "AssertionError")):
            status = "invalid"
        return V2TestCaseEvidence(selector, status, message)
