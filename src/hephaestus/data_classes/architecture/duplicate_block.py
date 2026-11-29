from dataclasses import dataclass


@dataclass(frozen=True)
class DuplicateBlock:
    fingerprint: str
    location: str
