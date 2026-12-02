from typing import Protocol

from hephaestus.data_classes.architecture.v2_design_artifacts import V2DesignArtifacts
from hephaestus.data_classes.architecture.v2_design_request import V2DesignRequest
from hephaestus.data_classes.architecture.v2_existing_source_files import V2ExistingSourceFiles


class V2ExistingSourceDesignPort(Protocol):
    def prepare(self, request: V2DesignRequest, pinned: V2ExistingSourceFiles) -> V2DesignArtifacts: ...
