from dataclasses import dataclass


@dataclass(frozen=True)
class V2RequirementSpan:
    id: str
    start: int
    end: int
    text: str
