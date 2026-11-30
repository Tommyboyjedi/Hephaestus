from dataclasses import dataclass

from hephaestus.data_classes.reports.behaviour_node import BehaviourNode


@dataclass(frozen=True)
class BehaviourTree:
    nodes: tuple[BehaviourNode, ...]
