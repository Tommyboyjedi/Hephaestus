from dataclasses import dataclass


@dataclass(frozen=True)
class Escalation:
    target: str
    reason: str
    legacy: bool = False
