from dataclasses import dataclass


@dataclass(frozen=True)
class V2ProtocolShape:
    methods: tuple[str, ...]
    signatures: tuple[str, ...]
