from dataclasses import dataclass

from hephaestus.data_classes.reports.behaviour_tree import BehaviourTree
from hephaestus.data_classes.reports.role_failure import RoleFailure


@dataclass(frozen=True)
class BehaviourSubdivision:
    parent_id: str
    child_ids: tuple[str, ...]
    tree: BehaviourTree
    failure: RoleFailure
