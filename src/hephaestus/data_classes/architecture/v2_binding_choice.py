from dataclasses import dataclass


@dataclass(frozen=True)
class V2BindingChoice:
    """Semantic choice of an existing substitutable binding and new class name."""

    existing_implementation: str
    class_name: str
