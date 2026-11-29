from dataclasses import dataclass


@dataclass(frozen=True)
class DuplicationRules:
    minimum_statements: int = 4
    minimum_nodes: int = 60
