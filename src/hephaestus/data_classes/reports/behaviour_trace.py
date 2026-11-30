from dataclasses import dataclass


@dataclass(frozen=True)
class BehaviourTrace:
    id: str
    evidence: str
