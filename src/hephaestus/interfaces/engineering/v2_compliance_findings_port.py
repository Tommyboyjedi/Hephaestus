from typing import Protocol

from hephaestus.data_classes.engineering.v2_artifact_request import V2ArtifactRequest
from hephaestus.data_classes.engineering.v2_leaf_request import V2LeafRequest
from hephaestus.data_classes.reports.file_change import FileChange


class V2ComplianceFindingsPort(Protocol):
    def inspect(self, request: V2LeafRequest, test_only: bool) -> tuple[str, ...]: ...
    def preview(self, artifact: V2ArtifactRequest, change: FileChange) -> tuple[str, ...]: ...
