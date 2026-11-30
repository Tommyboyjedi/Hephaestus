import shutil
import subprocess
import sys
from pathlib import Path

import pytest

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

    @pytest.mark.parametrize(("expression", "expected"), [
        ("value.lower()", 1),
        ("(value.upper())", 0),
    ], ids=["killed-mutant", "equivalent-mutant"])
    def test_labelled_mutation_sensitivity(self, tmp_path: Path, expression: str, expected: int) -> None:
        source = Path(__file__).resolve().parents[2] / "examples/smoke/project"
        root = tmp_path / "mutation"
        shutil.copytree(source, root)
        path = root / "src/demo/services/upper_formatter.py"
        path.write_text(path.read_text().replace("value.upper()", expression))
        assert Composition().compliance().inspect(root) == ()
        result = subprocess.run([sys.executable, "-m", "pytest", "-q"],
                                cwd=root, capture_output=True, text=True, check=False)
        assert result.returncode == expected, result.stdout + result.stderr
        assert ("AssertionError" in result.stdout) == bool(expected)
