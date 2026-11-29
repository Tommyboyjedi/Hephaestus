from dataclasses import dataclass


@dataclass(frozen=True)
class BehaviourStep:
    description: str
    source_paths: tuple[str, ...]
    acceptance: tuple[str, ...]
