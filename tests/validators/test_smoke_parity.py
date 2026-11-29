import shutil
import subprocess
from pathlib import Path

from hephaestus.factories.composition import Composition


class TestSmokeParity:
    def test_smoke_baseline_passes_shared_architecture_gate(self) -> None:
        root = Path(__file__).resolve().parents[2] / "examples/smoke/project"
        assert Composition().compliance().inspect(root) == ()

    def test_smoke_baseline_passes_real_mandatory_quality(self, tmp_path: Path) -> None:
        source = Path(__file__).resolve().parents[2] / "examples/smoke/project"
        root = tmp_path / "smoke"
        shutil.copytree(source, root)
        for command in Composition().quality_commands(root):
            result = subprocess.run(command, cwd=root, capture_output=True, text=True, check=False)
            assert result.returncode == 0, " ".join(command) + "\n" + result.stdout + result.stderr
