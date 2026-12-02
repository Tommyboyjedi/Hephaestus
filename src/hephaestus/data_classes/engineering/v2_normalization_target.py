from dataclasses import dataclass

from hephaestus.data_classes.architecture.v2_existing_source_authority import (
    V2ExistingSourceAuthority,
)


@dataclass(frozen=True)
class V2NormalizationTarget:
    path: str
    authority: V2ExistingSourceAuthority
    finding: str
