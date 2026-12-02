from dataclasses import dataclass


@dataclass(frozen=True)
class V2Symbol:
    id: str
    path: str
    module: str
    name: str
    methods: tuple[str, ...]
    prospective: bool
