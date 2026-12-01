from dataclasses import dataclass

from hephaestus.data_classes.engineering.v2_leaf_request import V2LeafRequest
from hephaestus.data_classes.repository.manifest import Manifest
from hephaestus.enums.v2_artifact_kind import V2ArtifactKind


@dataclass(frozen=True)
class V2ArtifactRequest:
    leaf: V2LeafRequest
    expected: Manifest
    kind: V2ArtifactKind
    append_test: bool = False
    replace_source: bool = False
    replace_test: bool = False
