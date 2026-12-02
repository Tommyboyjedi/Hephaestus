from typing import Protocol

from hephaestus.data_classes.engineering.v2_commission import V2Commission


class V2PiTransportPort(Protocol):
    def invoke(self, commission: V2Commission) -> str: ...
