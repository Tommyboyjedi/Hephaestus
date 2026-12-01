from dataclasses import dataclass


@dataclass(frozen=True)
class V2CompositionAuthority:
    protocol_path: str
    implementation_path: str
