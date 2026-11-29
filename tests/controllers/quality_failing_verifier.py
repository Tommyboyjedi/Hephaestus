from pathlib import Path

from hephaestus.data_classes.verification.command_result import CommandResult
from tests.controllers.fake_verifier import FakeVerifier


class QualityFailingVerifier:
    def __init__(self, tool: str) -> None:
        self.tool = tool

    def execute(self, command: tuple[str, ...], workspace: Path) -> CommandResult:
        result = FakeVerifier().execute(command, workspace)
        if self.tool in command and "value: int = 2" in (
                workspace / "src/demo/data_classes/value.py").read_text():
            return CommandResult(1, "mandatory quality failure")
        return result
