from pathlib import Path

from hephaestus.data_classes.verification.command_result import CommandResult


class V2ImportMutator:
    def __init__(self, path: str, defect: str) -> None:
        self.path = path
        self.defect = defect

    def execute(self, command: tuple[str, ...], workspace: Path) -> CommandResult:
        target = workspace / self.path
        if self.defect == "assertion":
            target.write_text(target.read_text().replace("== 'über'", "== 'wrong'"))
        if self.defect == "foreign":
            (workspace / "foreign.txt").write_text("unauthorized")
        return CommandResult(int(self.defect == "failed"), "")
