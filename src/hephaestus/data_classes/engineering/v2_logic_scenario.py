from dataclasses import dataclass


@dataclass(frozen=True)
class V2LogicScenario:
    description: str
    symbols: tuple[str, ...]
    body: str
