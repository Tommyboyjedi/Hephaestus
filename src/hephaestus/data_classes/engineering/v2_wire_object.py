from dataclasses import dataclass


@dataclass(frozen=True)
class V2WireObject:
    pairs: tuple[tuple[str, object], ...]
