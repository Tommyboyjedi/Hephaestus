import subprocess
import sys
from pathlib import Path

from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.architecture.v2_symbol_declaration import V2SymbolDeclaration
from hephaestus.data_classes.architecture.v2_symbol_request import V2SymbolRequest
from hephaestus.data_classes.engineering.v2_call_scenario import V2CallScenario
from hephaestus.data_classes.engineering.v2_test_render_request import V2TestRenderRequest
from hephaestus.factories.composition import Composition
from hephaestus.services.file_inventory import FileInventory


class TestV2Generalization:
    def test_numeric_behaviour_with_constructor_arguments(self, tmp_path: Path) -> None:
        root = tmp_path / "project"
        source = "widgets/services/accumulator.py"
        target = "tests/services/test_accumulator.py"
        (root / source).parent.mkdir(parents=True)
        (root / target).parent.mkdir(parents=True)
        (root / "widgets/__init__.py").write_text("")
        (root / "widgets/services/__init__.py").write_text("")
        (root / "tests/__init__.py").write_text("")
        (root / "tests/services/__init__.py").write_text("")
        command = (sys.executable, "-m", "pytest", "-q")
        policy = Policy((source,), (target,), (), (command,), command, (1,), (), 3, 60)
        baseline = FileInventory().scan(root)
        symbols = V2SymbolRequest(root, policy, (
            V2SymbolDeclaration(source, "Accumulator", ("add",)),
        ), (source,), ".", baseline)
        binding = Composition().v2_symbols(symbols)[0]
        request = V2TestRenderRequest(symbols, baseline, "BH-007.2", target, (
            V2CallScenario("Add negative integer", binding.id, "add", (-3,), 4, (7,)),
        ), require_find_spec=False)
        compiled = Composition().compile_v2_tests(request)
        assert compiled.file.content is not None
        assert "_v2_path('widgets/services/accumulator.py').is_file()" in compiled.file.content
        assert "assert Accumulator(7).add(-3) == 4" in compiled.file.content
        assert compiled.selectors == (target + "::TestAccumulator::test_bh_007_2",)
        (root / target).write_text(compiled.file.content)
        red = subprocess.run(command, check=False, cwd=root, capture_output=True, text=True, timeout=60)
        assert red.returncode == 1 and "AssertionError" in red.stdout, red.stdout + red.stderr
        (root / source).write_text(
            "class Accumulator:\n"
            "    def __init__(self, value: int) -> None:\n"
            "        self.value = value\n"
            "    def add(self, amount: int) -> int:\n"
            "        return self.value + amount\n")
        green = subprocess.run(command, check=False, cwd=root, capture_output=True, text=True, timeout=60)
        assert green.returncode == 0 and "1 passed" in green.stdout, green.stdout + green.stderr
