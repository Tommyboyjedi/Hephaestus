from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ConsumerSite:
    module: str
    receiver: str
