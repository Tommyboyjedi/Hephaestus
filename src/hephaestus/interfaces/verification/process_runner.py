from __future__ import annotations

from typing import Protocol

from hephaestus.data_classes.verification.process_output import ProcessOutput
from hephaestus.data_classes.verification.process_spec import ProcessSpec


class ProcessRunner(Protocol):
    def execute(self, spec: ProcessSpec) -> ProcessOutput: ...
