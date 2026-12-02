import json
from dataclasses import asdict

from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.data_classes.engineering.v2_reasoning_decision import V2ReasoningDecision
from hephaestus.data_classes.engineering.v2_reasoning_settings import V2ReasoningSettings
from hephaestus.data_classes.engineering.v2_wire_reply import V2WireReply
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.v2_pi_transport_port import V2PiTransportPort
from hephaestus.interfaces.engineering.v2_reasoning_codec_port import V2ReasoningCodecPort


class V2ReasoningGateway:
    def __init__(self, codec: V2ReasoningCodecPort, settings: V2ReasoningSettings) -> None:
        self.codec = codec
        self.settings = settings

    def decide(self, commission: V2Commission) -> V2ReasoningDecision:
        serialized = json.dumps(asdict(commission))
        if len(serialized.encode()) > self.settings.limits.review_chars:
            raise EngineeringError("V2 reasoning context exceeds bounded evidence budget")
        self.settings.journal.record("v2-commission", serialized)
        if self.settings.pi is not None:
            raw = self._invoke(self.settings.pi, commission)
        else:
            raw = self.settings.transport(commission)
        if not isinstance(raw, str) or len(raw.encode()) > self.settings.limits.review_chars:
            raise EngineeringError("V2 reasoning transport returned an invalid or oversized reply")
        self.settings.journal.record("v2-reply", json.dumps({"kind": commission.kind, "text": raw}))
        return self.codec.decode(V2WireReply(commission.kind, raw))

    def _invoke(self, transport: V2PiTransportPort, commission: V2Commission) -> str:
        return transport.invoke(commission)
