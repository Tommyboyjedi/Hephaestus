from dataclasses import dataclass

from hephaestus.data_classes.architecture.v2_composition_authority import V2CompositionAuthority
from hephaestus.data_classes.architecture.v2_existing_source_authority import (
    V2ExistingSourceAuthority,
)


@dataclass(frozen=True)
class V2WorkTarget:
    """Operator-approved artifact authority; never a model-proposed path."""

    source_path: str
    test_path: str
    composition: V2CompositionAuthority | None = None
    existing: V2ExistingSourceAuthority | None = None

    @property
    def source_paths(self) -> tuple[str, ...]:
        if self.composition is None:
            return (self.source_path,)
        return (self.source_path, self.composition.protocol_path, self.composition.implementation_path)
