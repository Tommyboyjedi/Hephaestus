from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Contract:
    implementation_file: str
    implementation: str
    protocol_file: str
    protocol: str
    consumer_file: str
    consumer: str
