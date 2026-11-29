import shutil
from pathlib import Path


class ArchitectureFixtures:
    @staticmethod
    def isolated(tmp_path: Path) -> Path:
        shutil.copytree(Path(__file__).resolve().parents[2] / "src", tmp_path / "src")
        shutil.copy(Path(__file__).resolve().parents[2] / "architecture.json", tmp_path / "architecture.json")
        return tmp_path
