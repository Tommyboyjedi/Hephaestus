from dataclasses import dataclass

from hephaestus.data_classes.verification.v2_test_run import V2TestRun
from hephaestus.enums.v2_leaf_phase import V2LeafPhase


@dataclass(frozen=True)
class V2TestExpectation:
    phase: V2LeafPhase
    baseline: V2TestRun
    selected: tuple[str, ...]
    red_codes: tuple[int, ...]
