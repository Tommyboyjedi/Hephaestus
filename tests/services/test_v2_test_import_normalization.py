from dataclasses import replace
from pathlib import Path

import pytest

from hephaestus.data_classes.engineering.v2_logic_scenario import V2LogicScenario
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from hephaestus.services.file_inventory import FileInventory
from tests.services.v2_compiler_fixture import V2CompilerFixture


class TestV2TestImportNormalization:
    def test_exact_redundant_imports_preserve_compiled_assertions(self, tmp_path: Path) -> None:
        request = V2CompilerFixture().request(tmp_path)
        scenario = request.scenarios[1]
        assert isinstance(scenario, V2LogicScenario)
        prefix = ("from src.demo.services.lower_formatter import LowerFormatter\n"
                  "from src.demo.services.upper_formatter import UpperFormatter\n"
                  "from src.demo.services.report import Report\n")
        amended = replace(request, scenarios=(request.scenarios[0], replace(scenario, body=prefix + scenario.body)))
        composition = Composition()
        assert composition.compile_v2_tests(amended) == composition.compile_v2_tests(request)
        assert FileInventory().scan(request.symbols.root) == request.baseline

    @pytest.mark.parametrize("prefix", [
        "from os import system\n",
        "from src.demo.services.report import Report as Other\n",
        "from src.demo.services.report import *\n",
        "from .report import Report\n",
        "from src.demo.services.report import LowerFormatter\n",
        "import src.demo.services.report\n",
        "assert True\nfrom src.demo.services.report import Report\n",
        "if True:\n    from src.demo.services.report import Report\n",
    ])
    def test_nonredundant_imports_are_never_removed(self, tmp_path: Path, prefix: str) -> None:
        request = V2CompilerFixture().request(tmp_path)
        scenario = request.scenarios[1]
        assert isinstance(scenario, V2LogicScenario)
        with pytest.raises(EngineeringError):
            Composition().compile_v2_tests(replace(
                request, scenarios=(replace(scenario, body=prefix + scenario.body),)))
        assert FileInventory().scan(request.symbols.root) == request.baseline
