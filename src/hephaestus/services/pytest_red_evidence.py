from pathlib import Path
from xml.etree import ElementTree

from hephaestus.configuration.engineering_limits import EngineeringLimits


class PytestRedEvidence:
    def __init__(self, limits: EngineeringLimits) -> None:
        self.limits = limits

    def inspect(self, report: Path, paths: tuple[str, ...]) -> tuple[str, ...]:
        return self.inspect_focused(report, (paths, False, None))

    def inspect_focused(self, report: Path, selection: tuple[tuple[str, ...], bool, int | None]) -> tuple[str, ...]:
        paths, allow_satisfied, code = selection
        focused = any("::" in path for path in paths)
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
        observed: set[str] = set()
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
                selector = self._selector(case) if focused else case.get("file", "")
                selected = selector in paths
                if selected:
                    observed.add(selector)
                if selected and case.findall("skipped"):
                    defects.append(name + ": proposed test skipped or xfailed")
                for failure in case.findall("failure"):
                    message = failure.get("message", "")
                    if not selected:
                        defects.append(name + ": failure outside new test paths")
                    elif not message.startswith(("assert ", "AssertionError")):
                        defects.append(name + ": non-assertion failure: " + message[:500])
                    else:
                        assertions += 1
        if focused and set(paths) != observed:
            defects.append("Not every commissioned test method was executed")
        if focused and code == 0 and assertions:
            defects.append("Successful pytest exit contradicts assertion failures")
        if not assertions and not (focused and allow_satisfied and code == 0 and observed == set(paths)):
            defects.append("No new behavioural assertion failure recorded")
        return tuple(defects)

    def outcomes(self, report: Path) -> tuple[tuple[str, str], ...]:
        root = ElementTree.fromstring(report.read_bytes())
        result = []
        for case in root.findall("testsuite/testcase"):
            identity = self._selector(case) + ":" + case.get("name", "")
            status = next((name for name in ("error", "failure", "skipped") if case.findall(name)), "pass")
            result.append((identity, status))
        return tuple(sorted(result))

    def _selector(self, case: ElementTree.Element) -> str:
        filename = case.get("file", "")
        class_name = case.get("classname", "").rsplit(".", 1)[-1]
        method = case.get("name", "").split("[", 1)[0]
        return filename + "::" + class_name + "::" + method
