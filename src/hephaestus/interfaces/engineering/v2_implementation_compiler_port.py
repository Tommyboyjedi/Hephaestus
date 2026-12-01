from typing import Protocol

from hephaestus.data_classes.engineering.v2_implementation_request import V2ImplementationRequest
from hephaestus.data_classes.reports.file_change import FileChange


class V2ImplementationCompilerPort(Protocol):
    def compile(self, request: V2ImplementationRequest) -> FileChange: ...
