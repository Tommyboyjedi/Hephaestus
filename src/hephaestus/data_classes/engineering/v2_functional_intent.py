from dataclasses import dataclass


@dataclass(frozen=True)
class V2FunctionalIntent:
    given: str
    when: str
    then: str
    requirements: tuple[str, ...]
