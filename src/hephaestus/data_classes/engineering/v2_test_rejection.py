from dataclasses import dataclass


@dataclass(frozen=True)
class V2TestRejection:
    diagnostic: str
