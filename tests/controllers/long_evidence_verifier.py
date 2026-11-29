from pathlib import Path

from hephaestus.data_classes.verification.command_result import CommandResult
from tests.controllers.fake_verifier import FakeVerifier


class LongEvidenceVerifier:
    def __init__(self, excessive: bool) -> None:
        self.excessive = excessive

    def execute(self, command: tuple[str, ...], workspace: Path) -> CommandResult:
        result = FakeVerifier().execute(command, workspace)
        if result.code:
            return CommandResult(1, "actual failure at start\n" + "x" * (
                410_000 if self.excessive else 20_000))
        return result
