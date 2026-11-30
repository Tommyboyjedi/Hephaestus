from dataclasses import dataclass

from hephaestus.data_classes.reports.behaviour import Behaviour


@dataclass(frozen=True)
class BehaviourSpecification:
    behaviours: tuple[Behaviour, ...]
    constraint_refs: tuple[str, ...]
