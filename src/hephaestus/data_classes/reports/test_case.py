from dataclasses import dataclass


@dataclass(frozen=True)
class TestCase:
    description: str
    body: str
