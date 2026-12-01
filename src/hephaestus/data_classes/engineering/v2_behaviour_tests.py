from dataclasses import dataclass

from hephaestus.data_classes.reports.behaviour import Behaviour


@dataclass(frozen=True)
class V2BehaviourTests:
    behaviour: Behaviour
    selectors: tuple[str, ...]
    fingerprint: str
