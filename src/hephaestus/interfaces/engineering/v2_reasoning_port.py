from typing import Protocol

from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.data_classes.engineering.v2_reasoning_decision import V2ReasoningDecision


class V2ReasoningPort(Protocol):
    def decide(self, commission: V2Commission) -> V2ReasoningDecision: ...
