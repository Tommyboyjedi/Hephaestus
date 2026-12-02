from dataclasses import dataclass

from hephaestus.data_classes.architecture.v2_symbol import V2Symbol
from hephaestus.data_classes.engineering.v2_test_scenario import V2TestScenario


@dataclass(frozen=True)
class V2TestBodyRequest:
    scenario: V2TestScenario
    catalog: tuple[V2Symbol, ...]
    require_find_spec: bool
