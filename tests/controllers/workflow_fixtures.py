import json
import subprocess
from pathlib import Path

from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.engineering.job import Job


class WorkflowFixtures:
    @staticmethod
    def repository(tmp_path: Path) -> Path:
        root = tmp_path / "repo"
        root.mkdir()
        (root / "src/demo/data_classes").mkdir(parents=True)
        (root / "tests/data_classes").mkdir(parents=True)
        (root / "src/demo/data_classes/value.py").write_text("from dataclasses import dataclass\n\n\n@dataclass(frozen=True)\nclass Value:\n    value: int = 1\n")
        (root / "tests/data_classes/test_old.py").write_text("from src.demo.data_classes.value import Value\n\n\nclass TestOld:\n    def test_existing(self) -> None:\n        assert isinstance(Value().value, int)\n")
        (root / "architecture.json").write_text(json.dumps({"bindings": [], "exceptions": [
            {"name": "data_classes.value.Value", "reason": "Immutable test value", "methods": []}]}))
        for command in (["init"], ["add", "."], ["-c", "user.name=Test", "-c",
            "user.email=test@example.invalid", "commit", "-m", "baseline"]):
            subprocess.run(["git", *command], cwd=root, check=True, capture_output=True)
        return root

    @staticmethod
    def job(repository: Path, output: Path) -> Job:
        return Job(repository, "HEAD", "new value", output,
                   Policy(("src/*",), ("tests/*",), (), (("verify",),), ("red",), (1,), ("src/demo/data_classes/value.py:Value",), 2, 10))
