from dataclasses import dataclass, field

from hephaestus.data_classes.architecture.v2_symbol_request import V2SymbolRequest
from hephaestus.data_classes.engineering.v2_test_scenario import V2TestScenario
from hephaestus.data_classes.repository.manifest import Manifest


@dataclass(frozen=True)
class V2TestRenderRequest:
    symbols: V2SymbolRequest
    baseline: Manifest
    behaviour_id: str
    target: str
    scenarios: tuple[V2TestScenario, ...]
    require_find_spec: bool = True
    accepted_tests: Manifest = field(default_factory=lambda: Manifest(()))
