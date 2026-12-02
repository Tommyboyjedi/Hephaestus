from typing import Protocol

from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind


class V2PiPromptPort(Protocol):
    def system(self, kind: V2ReasoningKind, limits: EngineeringLimits) -> str: ...
