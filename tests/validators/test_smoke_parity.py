from pathlib import Path

from hephaestus.factories.composition import Composition


class TestSmokeParity:
    def test_smoke_baseline_passes_shared_architecture_gate(self) -> None:
        root = Path(__file__).resolve().parents[2] / "examples/smoke/project"
        assert Composition().compliance().inspect(root) == ()
