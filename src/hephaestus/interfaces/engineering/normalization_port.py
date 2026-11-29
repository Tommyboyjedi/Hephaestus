from pathlib import Path
from typing import Protocol

from hephaestus.data_classes.engineering.normalization_request import NormalizationRequest


class NormalizationPort(Protocol):
    def run(self, request: NormalizationRequest) -> Path | None: ...
