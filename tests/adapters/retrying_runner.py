from hephaestus.data_classes.verification.process_output import ProcessOutput
from hephaestus.data_classes.verification.process_spec import ProcessSpec


class RetryingRunner:
    def __init__(self) -> None:
        self.calls = 0

    def execute(self, spec: ProcessSpec) -> ProcessOutput:
        self.calls += 1
        if self.calls == 1:
            return ProcessOutput(1, "", "transient bridge failure")
        return ProcessOutput(0, '{"blocked":"requires decision"}', "")
