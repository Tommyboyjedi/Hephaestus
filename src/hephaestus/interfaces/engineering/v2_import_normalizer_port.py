from typing import Protocol

from hephaestus.data_classes.engineering.v2_import_normalization_request import (
    V2ImportNormalizationRequest,
)
from hephaestus.data_classes.engineering.v2_rendered_tests import V2RenderedTests


class V2ImportNormalizerPort(Protocol):
    def normalize(self, request: V2ImportNormalizationRequest) -> V2RenderedTests: ...
