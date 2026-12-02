from dataclasses import dataclass

from hephaestus.data_classes.engineering.v2_test_scenario import V2TestScenario


@dataclass(frozen=True)
class V2TestDecision:
    scenarios: tuple[V2TestScenario, ...]
