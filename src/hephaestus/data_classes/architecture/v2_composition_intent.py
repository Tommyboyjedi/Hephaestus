from dataclasses import dataclass


@dataclass(frozen=True)
class V2CompositionIntent:
    """Semantic names and one new operation name per inherited contract method."""

    protocol_name: str
    implementation_name: str
    method_names: tuple[str, ...]
