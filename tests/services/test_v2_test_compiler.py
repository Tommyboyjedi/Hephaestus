import ast
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from hephaestus.data_classes.engineering.v2_call_scenario import V2CallScenario
from hephaestus.data_classes.engineering.v2_logic_scenario import V2LogicScenario
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from hephaestus.services.file_inventory import FileInventory
from tests.services.v2_compiler_fixture import V2CompilerFixture


class TestV2TestCompiler:
    def test_controller_generated_imports_reach_red_then_green(self, tmp_path: Path) -> None:
        request = V2CompilerFixture().request(tmp_path)
        root = request.symbols.root
        original = FileInventory().scan(root)
        result = Composition().compile_v2_tests(request)
        assert result == Composition().compile_v2_tests(request)
        assert FileInventory().scan(root) == original
        assert result.file.content is not None
        assert "_v2_find_spec('src.demo.services.lower_formatter') is not None" in result.file.content
        assert "from src.demo.services.lower_formatter import LowerFormatter" in result.file.content
        assert "module_from_spec" not in result.file.content
        tree = ast.parse(result.file.content)
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                imports = [(index, statement) for index, statement in enumerate(node.body)
                           if isinstance(statement, ast.ImportFrom)]
                prospective = next(index for index, statement in imports
                                   if statement.module == "src.demo.services.lower_formatter")
                guard = node.body[prospective - 1]
                assert isinstance(guard, ast.Assert)
                assert "_v2_find_spec" in ast.unparse(guard)
                assert all(index < prospective - 1 for index, statement in imports
                           if statement.module != "src.demo.services.lower_formatter")
        assert result.selectors == (
            request.target + "::TestLowerFormatter::test_bh_001",
            request.target + "::TestLowerFormatter::test_bh_001_02",
        )
        target = root / result.file.path
        target.write_text(result.file.content)
        red = subprocess.run([sys.executable, "-m", "pytest", "-q"], check=False, cwd=root,
                             capture_output=True, text=True, timeout=60)
        assert red.returncode == 1, red.stdout + red.stderr
        assert "2 failed, 2 passed" in red.stdout and "AssertionError" in red.stdout
        (root / "src/demo/services/lower_formatter.py").write_text(
            "class LowerFormatter:\n    def format(self, value: str) -> str:\n        return value.lower()\n")
        green = subprocess.run([sys.executable, "-m", "pytest", "-q"], check=False, cwd=root,
                               capture_output=True, text=True, timeout=60)
        assert green.returncode == 0, green.stdout + green.stderr
        assert "4 passed" in green.stdout
        assert FileInventory().scan(root).includes(original)

    def test_scenario_count_is_not_an_arbitrary_contract_limit(self, tmp_path: Path) -> None:
        request = V2CompilerFixture().request(tmp_path)
        lower = next(symbol for symbol in Composition().v2_symbols(request.symbols) if symbol.prospective)
        scenarios = tuple(V2CallScenario(f"case {index}", lower.id, "format",
                                         (f"ABC{index}",), f"abc{index}") for index in range(10))
        result = Composition().compile_v2_tests(replace(request, scenarios=scenarios))
        assert len(result.selectors) == len(scenarios)
        assert result.file.content is not None

    @pytest.mark.parametrize("body", [
        "import importlib\nassert True",
        "assert __import__('os')",
        "LowerFormatter = None\nassert True",
        "assert _v2_find_spec('x')",
        "value = 1",
        "def helper():\n    pass\nassert True",
        "assert True\nbreak",
    ])
    def test_invalid_reasoning_logic_is_rejected_without_writes(self, tmp_path: Path, body: str) -> None:
        request = V2CompilerFixture().request(tmp_path)
        symbol = Composition().v2_symbols(request.symbols)[0]
        request = replace(request, scenarios=(V2LogicScenario("invalid", (symbol.id,), body),))
        before = FileInventory().scan(request.symbols.root)
        with pytest.raises((EngineeringError, SyntaxError)):
            Composition().compile_v2_tests(request)
        assert FileInventory().scan(request.symbols.root) == before

    @pytest.mark.parametrize("defect", ["unknown", "method", "nan", "empty", "original", "outside"])
    def test_typed_scenario_authority(self, tmp_path: Path, defect: str) -> None:
        request = V2CompilerFixture().request(tmp_path)
        lower = next(symbol for symbol in Composition().v2_symbols(request.symbols) if symbol.prospective)
        scenario = V2CallScenario("case", lower.id, "format", ("ABC",), "abc")
        options = {
            "unknown": replace(request, scenarios=(replace(scenario, symbol_id="SYM-999"),)),
            "method": replace(request, scenarios=(replace(scenario, method="unknown"),)),
            "nan": replace(request, scenarios=(replace(scenario, expected=float("nan")),)),
            "empty": replace(request, scenarios=()),
            "original": replace(request, target="tests/services/test_report.py"),
            "outside": replace(request, target="../test_bad.py"),
        }
        with pytest.raises(EngineeringError):
            Composition().compile_v2_tests(options[defect])

    def test_only_verified_campaign_tests_can_be_appended(self, tmp_path: Path) -> None:
        request = V2CompilerFixture().request(tmp_path)
        first = Composition().compile_v2_tests(request)
        assert first.file.content is not None
        path = request.symbols.root / request.target
        path.write_text(first.file.content)
        followup = replace(request, behaviour_id="BH-002")
        with pytest.raises(EngineeringError, match="verified accepted"):
            Composition().compile_v2_tests(followup)
        followup = replace(followup, accepted_tests=FileInventory().scan(request.symbols.root))
        second = Composition().compile_v2_tests(followup)
        assert second.file.content is not None
        assert second.file.content.startswith(first.file.content)
        assert second.selectors[0].endswith("::test_bh_002")
        with pytest.raises(EngineeringError, match="identity already exists"):
            Composition().compile_v2_tests(replace(followup, behaviour_id="BH-001"))
        path.write_text(first.file.content + "\n# unauthorized edit\n")
        with pytest.raises(EngineeringError, match="verified accepted"):
            Composition().compile_v2_tests(followup)
