from dataclasses import dataclass


@dataclass(frozen=True)
class V2MethodLogic:
    method: str
    body: str
