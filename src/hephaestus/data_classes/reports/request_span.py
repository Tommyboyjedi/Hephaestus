from dataclasses import dataclass


@dataclass(frozen=True)
class RequestSpan:
    id: str
    text: str
    coverage_required: bool = True
