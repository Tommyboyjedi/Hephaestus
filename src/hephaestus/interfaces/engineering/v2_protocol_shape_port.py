from typing import Protocol

from hephaestus.data_classes.architecture.v2_protocol_shape import V2ProtocolShape


class V2ProtocolShapePort(Protocol):
    def extract(self, source: str, name: str) -> V2ProtocolShape: ...
