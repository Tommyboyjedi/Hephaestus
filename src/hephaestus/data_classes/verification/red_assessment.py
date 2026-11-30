from dataclasses import dataclass


@dataclass(frozen=True)
class RedAssessment:
    code: int
    structured: bool
    defects: tuple[str, ...] = ()
