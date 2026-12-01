from typing import Protocol

from hephaestus.data_classes.verification.v2_diagnostic_request import V2DiagnosticRequest


class V2DiagnosticReaderPort(Protocol):
    def read(self, request: V2DiagnosticRequest) -> tuple[str, ...]: ...
