from dataclasses import dataclass


@dataclass(frozen=True)
class V2BehaviourIntent:
    given: str
    when: str
    then: str
    requirements: tuple[str, ...]
