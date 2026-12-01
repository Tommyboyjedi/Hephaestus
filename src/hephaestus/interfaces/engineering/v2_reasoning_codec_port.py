from typing import Protocol

from hephaestus.data_classes.engineering.v2_reasoning_decision import V2ReasoningDecision
from hephaestus.data_classes.engineering.v2_wire_reply import V2WireReply


class V2ReasoningCodecPort(Protocol):
    def decode(self, reply: V2WireReply) -> V2ReasoningDecision: ...
