from dataclasses import dataclass


@dataclass(frozen=True)
class V2WorkTarget:
    """Operator-approved artifact authority; never a model-proposed path."""

    source_path: str
    test_path: str
