from dataclasses import dataclass

from hephaestus.data_classes.engineering.v2_artifact_request import V2ArtifactRequest
from hephaestus.data_classes.engineering.v2_rendered_tests import V2RenderedTests


@dataclass(frozen=True)
class V2ImportNormalizationRequest:
    artifact: V2ArtifactRequest
    rendered: V2RenderedTests
