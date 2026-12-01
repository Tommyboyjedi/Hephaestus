import ast
import json
from dataclasses import replace
from textwrap import dedent

from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.reports.behaviour import Behaviour
from hephaestus.data_classes.reports.file_change import FileChange
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.test_case import TestCase as LogicCase
from hephaestus.data_classes.reports.test_logic import TestLogic as FunctionalLogic


class CampaignSmokeTests:
    def propose(self, assignment: Assignment, behaviour: Behaviour) -> FileProposal:
        name = "tests/services/test_lower_formatter.py"
        if assignment.phase == "test_refactor":
            raw, _ = json.JSONDecoder().raw_decode(assignment.prompt.split("Assignment evidence:\n", 1)[1])
            file = raw["provisional_tests"]["files"][0]
            content = file["content"].replace("        import math\n", "")
            return FileProposal("Refactored focused behaviour", (FileChange(name, content),), "rationale")
        path = assignment.workspace / name
        before = path.read_text() if path.exists() else "class TestLowerFormatter:\n"
        identifier = behaviour.id.lower().replace("-", "_").replace(".", "_")
        body = self._body(behaviour.id)
        method = f"    def test_{identifier}(self) -> None:\n" + body
        code = before + ("\n" if path.exists() else "") + method
        return FileProposal("Independent focused behaviour", (FileChange(name, code),), "rationale")

    def logic(self, proposal: FileProposal) -> FunctionalLogic:
        content = proposal.files[0].content
        assert content is not None
        tree = ast.parse(content)
        method = tree.body[-1]
        assert isinstance(method, ast.ClassDef)
        node = method.body[-1]
        assert isinstance(node, ast.FunctionDef)
        body = dedent("".join(content.splitlines(keepends=True)[node.lineno:node.end_lineno]))
        return FunctionalLogic((LogicCase(proposal.description, body),))

    def _body(self, identifier: str) -> str:
        root = identifier.split(".")[0]
        if root == "BH-004":
            return ("        from src.demo.services.upper_formatter import UpperFormatter\n\n"
                    "        assert UpperFormatter().format('hello') == 'HELLO'\n")
        imports = (
            "        import importlib.util\n\n"
            "        assert importlib.util.find_spec('src.demo.services.lower_formatter') is not None\n"
            "        from src.demo.services.lower_formatter import LowerFormatter\n\n")
        cases = {
            "BH-001": ("HELLO", "hello"), "BH-002": ("", ""),
            "BH-003": ("ẞ", "ß"), "BH-005": ("MiXeD", "mixed"),
        }
        value, expected = cases[root]
        if identifier.endswith(".2") or root == "BH-005":
            imports = imports.rstrip("\n") + "\n        from src.demo.services.report import Report\n\n"
            result = f"        assert Report(LowerFormatter()).render({value!r}) == {expected!r}\n"
            if root == "BH-005":
                result += ("        from src.demo.services.upper_formatter import UpperFormatter\n\n"
                           "        assert Report(UpperFormatter()).render('hello') == 'HELLO'\n")
            return imports + result
        return imports + f"        assert LowerFormatter().format({value!r}) == {expected!r}\n"

    def inject_fault(self, assignment: Assignment, case: tuple[FileProposal, str, int]) -> FileProposal:
        proposal, mode, count = case
        file = proposal.files[0]
        assert file.content is not None
        raw, _ = json.JSONDecoder().raw_decode(assignment.prompt.split("Assignment evidence:\n", 1)[1])
        if mode in ("test_lint", "test_lint_exhausted", "test_refactor_regression", "refactored_oracle_veto"):
            if assignment.phase == "test_functional" or mode == "test_lint_exhausted":
                return replace(proposal, files=(replace(file, content=file.content + "        import math\n"),))
            assert "F401" in raw["refactor_target"] and raw["provisional_tests"]
            if mode == "test_refactor_regression" and count == 1:
                return replace(proposal, files=(replace(file, content=file.content.replace("== 'hello'", "== 'wrong'")),))
            if count == 2:
                assert raw["prior_rejections"] == 1 and raw["report_correction"]
        if mode in ("oracle_repair", "test_dispute", "dispute_unsupported") and assignment.phase in ("test_functional", "test_dispute_repair"):
            if count == 1 and assignment.phase == "test_functional":
                return replace(proposal, files=(replace(file, content=file.content.replace("== 'hello'", "== 'wrong'")),))
            assert "Wrong expected result" in raw["report_correction"]
            if mode == "test_dispute":
                assert raw["test_dispute"] and raw["rejected_tests"]
        return proposal
