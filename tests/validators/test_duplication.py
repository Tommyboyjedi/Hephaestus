import ast
from pathlib import Path

from hephaestus.configuration.duplication_rules import DuplicationRules
from hephaestus.data_classes.architecture.module_source import ModuleSource
from hephaestus.data_classes.architecture.source_index import SourceIndex
from hephaestus.factories.composition import Composition
from hephaestus.validators.duplication_inspector import DuplicationInspector
from tests.validators.architecture_fixtures import ArchitectureFixtures


class TestDuplication:
    def _code(self, name: str, argument: str) -> str:
        return (f"class {name}:\n    def run(self, {argument}: int) -> int:\n"
                f"        value = max({argument} + 1, 0)\n"
                "        if value > 10 and value % 2 == 0:\n            value = value * 2 + 3\n"
                "        result = value + 5 + value // 2\n"
                "        return result * 3 + value\n")

    def test_renamed_locals_and_formatting_detected(self) -> None:
        first = self._code("First", "amount")
        second = self._code("Second", "number").replace("value", "total")
        source = SourceIndex((ModuleSource("first", ast.parse(first), "first.py"),
                              ModuleSource("second", ast.parse(second), "second.py")))
        errors = DuplicationInspector(DuplicationRules()).inspect(source)
        assert any("ENG-022" in item and "first.py:First.run" in item
                   and "second.py:Second.run" in item for item in errors)

    def test_distinct_policy_not_conflated(self) -> None:
        first = self._code("First", "amount")
        second = self._code("Second", "amount").replace("value > 10", "value > 20")
        source = SourceIndex((ModuleSource("first", ast.parse(first), "first.py"),
                              ModuleSource("second", ast.parse(second), "second.py")))
        assert DuplicationInspector(DuplicationRules()).inspect(source) == ()

    def test_trivial_forwarding_not_flagged(self) -> None:
        code = "class A:\n    def run(self) -> int: return self.service.run()"
        source = SourceIndex((ModuleSource("a", ast.parse(code), "a.py"),
                              ModuleSource("b", ast.parse(code), "b.py")))
        assert DuplicationInspector(DuplicationRules()).inspect(source) == ()

    def test_shared_target_audit_rejects_clones(self, tmp_path: Path) -> None:
        root = ArchitectureFixtures.isolated(tmp_path)
        directory = root / "src/hephaestus/services"
        (directory / "first.py").write_text(self._code("First", "amount"))
        (directory / "second.py").write_text(self._code("Second", "number"))
        assert any("ENG-022" in issue for issue in Composition().compliance().inspect(root))
