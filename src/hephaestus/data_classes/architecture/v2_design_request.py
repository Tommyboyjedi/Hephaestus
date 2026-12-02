from dataclasses import dataclass
from pathlib import Path

from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.architecture.v2_binding_choice import V2BindingChoice
from hephaestus.data_classes.architecture.v2_composition_plan import V2CompositionPlan
from hephaestus.data_classes.architecture.v2_existing_source_authority import (
    V2ExistingSourceAuthority,
)
from hephaestus.data_classes.repository.manifest import Manifest


@dataclass(frozen=True)
class V2DesignRequest:
    root: Path
    policy: Policy
    manifest: Manifest
    package_root: str
    approved_source_paths: tuple[str, ...]
    target: str
    choice: V2BindingChoice
    composition: V2CompositionPlan | None = None
    existing: V2ExistingSourceAuthority | None = None
    import_root: str | None = None
