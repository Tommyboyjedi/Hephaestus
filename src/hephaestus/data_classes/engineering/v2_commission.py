from dataclasses import dataclass

from hephaestus.data_classes.reports.behaviour import Behaviour
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind


@dataclass(frozen=True)
class V2Commission:
    kind: V2ReasoningKind
    behaviour: Behaviour | None
    facts: tuple[tuple[str, str], ...]
    correction: str = ""
