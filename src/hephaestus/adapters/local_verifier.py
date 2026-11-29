from pathlib import Path

from hephaestus.data_classes.verification.command_result import CommandResult
from hephaestus.data_classes.verification.process_spec import ProcessSpec
from hephaestus.interfaces.verification.process_runner import ProcessRunner


class LocalVerifier:
    def __init__(self, config: tuple[tuple[str, ...], int], runner: ProcessRunner) -> None:
        self.prefix, self.timeout = config
        self.runner = runner

    def execute(self, command: tuple[str, ...], workspace: Path) -> CommandResult:
        result = self.runner.execute(ProcessSpec((*self.prefix, *command), workspace, self.timeout))
        return CommandResult(
            result.code, result.stdout + ("\n" + result.stderr if result.stderr else ""),
        )
