from dataclasses import dataclass

from hephaestus.data_classes.reports.behaviour import Behaviour


@dataclass(frozen=True)
class BehaviourNode:
    behaviour: Behaviour
    parent_id: str | None = None
    depth: int = 0
    child_ids: tuple[str, ...] = ()
