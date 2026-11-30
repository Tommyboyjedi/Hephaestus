from hephaestus.data_classes.verification.process_output import ProcessOutput
from hephaestus.data_classes.verification.process_spec import ProcessSpec


class ContextRunner:
    def __init__(self, outputs: tuple[str, ...]) -> None:
        self.outputs = outputs
        self.requests: list[ProcessSpec] = []

    def execute(self, spec: ProcessSpec) -> ProcessOutput:
        self.requests.append(spec)
        return ProcessOutput(0, self.outputs[min(len(self.requests) - 1, len(self.outputs) - 1)], "")
