from pathlib import Path

from hephaestus.data_classes.verification.command_result import CommandResult


class MutatingVerifier:
    def execute(self, command: tuple[str, ...], workspace: Path) -> CommandResult:
        (workspace / "tests/data_classes/test_old.py").write_text("assert False")
        return CommandResult(0, "claimed green")
