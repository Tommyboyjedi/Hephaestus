from dataclasses import replace
from pathlib import Path

from hephaestus.data_classes.engineering.v2_call_scenario import V2CallScenario
from hephaestus.factories.composition import Composition
from tests.services.v2_compiler_fixture import V2CompilerFixture


class TestV2TestCompilerCardinality:
    def test_scenario_count_is_not_an_arbitrary_contract_limit(self, tmp_path: Path) -> None:
        request = V2CompilerFixture().request(tmp_path)
        lower = next(symbol for symbol in Composition().v2_symbols(request.symbols) if symbol.prospective)
        scenarios = tuple(V2CallScenario(f"case {index}", lower.id, "format",
                                         (f"ABC{index}",), f"abc{index}") for index in range(10))
        result = Composition().compile_v2_tests(replace(request, scenarios=scenarios))
        assert len(result.selectors) == len(scenarios)
        assert result.file.content is not None
