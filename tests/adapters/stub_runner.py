from hephaestus.data_classes.verification.process_output import ProcessOutput
from hephaestus.data_classes.verification.process_spec import ProcessSpec


class StubRunner:
    def __init__(self, output: ProcessOutput) -> None:
        self.output = output
        self.request: ProcessSpec | None = None

    def execute(self, spec: ProcessSpec) -> ProcessOutput:
        self.request = spec
        return self.output
