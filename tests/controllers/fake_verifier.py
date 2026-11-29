from pathlib import Path

from hephaestus.data_classes.verification.command_result import CommandResult


class FakeVerifier:
    def execute(self, command: tuple[str, ...], workspace: Path) -> CommandResult:
        is_red = ((workspace / "tests/data_classes/test_value.py").exists()
                  and "value: int = 2" not in (workspace / "src/demo/data_classes/value.py").read_text())
        return CommandResult(int(is_red), "controlled result")
