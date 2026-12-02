from dataclasses import dataclass


@dataclass(frozen=True)
class V2WorkAssignment:
    behaviour_id: str
    target_id: str
