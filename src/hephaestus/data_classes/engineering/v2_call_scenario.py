from dataclasses import dataclass

from hephaestus.data_classes.engineering.v2_literal import V2Literal


@dataclass(frozen=True)
class V2CallScenario:
    description: str
    symbol_id: str
    method: str
    arguments: tuple[V2Literal, ...]
    expected: V2Literal
    constructor: tuple[V2Literal, ...] = ()
