from pathlib import Path

from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.engineering.workspace_settings import WorkspaceSettings
from hephaestus.data_classes.reports.file_change import FileChange
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.services.file_inventory import FileInventory
from hephaestus.services.workspace import Workspace


class ControlFixtures:
    @staticmethod
    def workspace(tmp_path: Path) -> Workspace:
        (tmp_path / "tests").mkdir()
        (tmp_path / "tests/test_existing.py").write_text("assert True")
        (tmp_path / "src").mkdir()
        return Workspace(tmp_path, WorkspaceSettings(Policy(("src/*",), ("tests/*",),
            ("src/locked.py",), (("true",),), ("true",), (1,), (), 3, 10), FileInventory()))

    @staticmethod
    def change(path: str, content: str = "x = 1") -> FileProposal:
        return FileProposal("fixture", (FileChange(path, content),), "summary")
