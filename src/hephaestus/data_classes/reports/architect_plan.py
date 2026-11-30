from dataclasses import dataclass

from hephaestus.data_classes.reports.behaviour_trace import BehaviourTrace

from hephaestus.data_classes.architecture.contract import Contract
from hephaestus.data_classes.reports.behaviour_step import BehaviourStep


@dataclass(frozen=True)
class ArchitectPlan:
    design: str
    contracts: tuple[Contract, ...]
    source_paths: tuple[str, ...]
    invariants: tuple[str, ...]
    acceptance: tuple[str, ...]
    architecture_manifest: str = ""
    steps: tuple[BehaviourStep, ...] = ()
    source_paths_omitted: bool = False
    trace: tuple[BehaviourTrace, ...] = ()
