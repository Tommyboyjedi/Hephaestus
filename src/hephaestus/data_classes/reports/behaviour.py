from dataclasses import dataclass


@dataclass(frozen=True)
class Behaviour:
    id: str
    given: str
    when: str
    then: str
    request_refs: tuple[str, ...]
