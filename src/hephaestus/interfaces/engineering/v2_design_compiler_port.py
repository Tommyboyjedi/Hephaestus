from typing import Protocol

from hephaestus.data_classes.architecture.v2_design_artifacts import V2DesignArtifacts
from hephaestus.data_classes.architecture.v2_design_request import V2DesignRequest


class V2DesignCompilerPort(Protocol):
    def compile(self, request: V2DesignRequest) -> V2DesignArtifacts: ...
