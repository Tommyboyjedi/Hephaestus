from pathlib import Path

from hephaestus.data_classes.verification.command_result import CommandResult


class FixedVerifier:
    def __init__(self, code: int) -> None:
        self.code = code

    def execute(self, command: tuple[str, ...], workspace: Path) -> CommandResult:
        return CommandResult(self.code, "fixed verification result")
