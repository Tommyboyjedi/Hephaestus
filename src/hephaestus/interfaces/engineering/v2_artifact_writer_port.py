from typing import Protocol

from hephaestus.data_classes.engineering.v2_artifact_request import V2ArtifactRequest
from hephaestus.data_classes.reports.file_change import FileChange


class V2ArtifactWriterPort(Protocol):
    def apply(self, request: V2ArtifactRequest, change: FileChange) -> None: ...
