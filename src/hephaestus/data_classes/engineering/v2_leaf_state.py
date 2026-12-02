from dataclasses import dataclass

from hephaestus.enums.v2_leaf_phase import V2LeafPhase


@dataclass(frozen=True)
class V2LeafState:
    behaviour_id: str
    baseline: str
    candidate: str
    phase: V2LeafPhase = V2LeafPhase.DESIGN
    sequence: int = 0
    design_checkpoint: str = ""
    implementation_checkpoint: str = ""
    observed_tests: str = ""
    frozen_tests: str = ""
    test_failures: int = 0
    implementation_failures: int = 0
    already_satisfied: bool = False
    vetoed_tests: tuple[str, ...] = ()
    rejected_implementations: tuple[str, ...] = ()
    rollback_target: str = ""
    resume_phase: V2LeafPhase | None = None
    diagnostic: str = ""
    test_refactors: int = 0
    source_refactors: int = 0
    source_recheck_pending: bool = False
