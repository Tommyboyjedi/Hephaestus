from dataclasses import dataclass


@dataclass(frozen=True)
class Advice:
    advice: str
    requires_operator: bool
