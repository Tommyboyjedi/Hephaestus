from typing import Protocol

from hephaestus.data_classes.architecture.v2_design_artifacts import V2DesignArtifacts
from hephaestus.data_classes.architecture.v2_design_request import V2DesignRequest


class V2CompositionRendererPort(Protocol):
    def compose(self, request: V2DesignRequest, base: V2DesignArtifacts) -> V2DesignArtifacts: ...
