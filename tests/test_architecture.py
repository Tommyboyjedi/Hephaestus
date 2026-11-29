"""Protect the self-governance gate against known architectural mutations."""

import json
import shutil
from pathlib import Path

import pytest

from hephaestus.composition import Composition





class ArchitectureFixtures:
    @staticmethod
    def isolated(tmp_path: Path) -> Path:
        shutil.copytree(Path(__file__).resolve().parents[1] / "src", tmp_path / "src")
        shutil.copy(Path(__file__).resolve().parents[1] / "architecture.json", tmp_path / "architecture.json")
        return tmp_path


class TestArchitecture:
    @pytest.fixture
    def isolated(self, tmp_path: Path) -> Path:
        return ArchitectureFixtures.isolated(tmp_path)

    def test_production_architecture(self) -> None:
        assert Composition().audit(Path(__file__).resolve().parents[1]) == ()

    def test_unregistered_behaviour_fails(self, isolated: Path) -> None:
        path = isolated / "src/hephaestus/new.py"
        path.write_text("class Rogue:\n    def run(self) -> None: pass\n")
        assert any("Unregistered class" in error for error in Composition().audit(isolated))

    def test_concrete_dependencies_fail(self, isolated: Path) -> None:
        path = isolated / "src/hephaestus/workflow.py"
        path.write_text(path.read_text().replace("team: TeamPort", "team: EngineeringTeam"))
        assert any("concrete dependency EngineeringTeam" in error for error in Composition().audit(isolated))

    def test_contract_must_actually_be_used(self, isolated: Path) -> None:
        path = isolated / "src/hephaestus/workflow.py"
        path.write_text(path.read_text().replace("self.services.standards.check(", "print("))
        assert any("unused contract method check" in error for error in Composition().audit(isolated))

    def test_method_size_and_arity_are_enforced(self, isolated: Path) -> None:
        path = isolated / "src/hephaestus/adapters.py"
        path.write_text(path.read_text().replace(
            "class PiAgent:\n", "class PiAgent:\n" + "    # padding\n" * 101).replace(
            "config: PiConfig, services: PiServices", "config: PiConfig, services: PiServices, x: int"))
        errors = Composition().audit(isolated)
        assert any("100 physical lines" in error for error in errors)
        assert any("two substantive parameters" in error for error in errors)

    def test_stale_exception_fails(self, isolated: Path) -> None:
        path = isolated / "architecture.json"
        registry = json.loads(path.read_text())
        registry["exceptions"].append({"name": "domain.Gone", "reason": "gone", "methods": []})
        path.write_text(json.dumps(registry))
        assert any("Stale registry entry" in error for error in Composition().audit(isolated))

    def test_value_exception_cannot_become_mutable(self, isolated: Path) -> None:
        path = isolated / "src/hephaestus/domain.py"
        path.write_text(path.read_text().replace("@dataclass(frozen=True)", "@dataclass", 1))
        assert any("domain.Assignment: exception is stale" in error for error in Composition().audit(isolated))

    def test_unrelated_protocol_annotation_cannot_hide_untyped_consumer(self, isolated: Path) -> None:
        path = isolated / "src/hephaestus/workflow.py"
        source = path.read_text().replace("team: TeamPort", "team: object", 1)
        path.write_text(source)
        assert any("registered consumer boundary lacks exact Protocol type"
                   in error for error in Composition().audit(isolated))

    def test_standalone_functions_and_conditional_complexity(self, isolated: Path) -> None:
        path = isolated / "src/hephaestus/new.py"
        path.write_text(
            "def rogue(a: int, b: int, c: int) -> int:\n"
            "    if a: return 1\n"
            "    elif b: return 2\n"
            "    elif c: return 3\n"
            "    else: return 0\n")
        errors = Composition().audit(isolated)
        assert any("ENG-001" in error for error in errors)
        assert any("ENG-004" in error for error in errors)
        assert any("ENG-006" in error for error in errors)

    @pytest.mark.parametrize("source", [
        "MAX_AUTHORITY_CHARS = 128000\n",
        "class Service:\n    def process(self, value: dict[str, str]) -> str: return ''\n",
        "class Service:\n    def process(self) -> dict[str, str]: return {}\n",
    ])
    def test_new_object_rules_are_hard_gates(self, isolated: Path, source: str) -> None:
        path = isolated / "src/hephaestus/new.py"
        path.write_text(source)
        assert any("ENG-008" in issue or "ENG-005" in issue
                   for issue in Composition().audit(isolated))
