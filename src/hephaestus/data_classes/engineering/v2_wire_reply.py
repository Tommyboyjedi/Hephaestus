from dataclasses import dataclass

from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind


@dataclass(frozen=True)
class V2WireReply:
    """Commission identity is provided by the caller, not by the model."""

    kind: V2ReasoningKind
    text: str
