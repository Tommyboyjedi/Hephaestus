"""Protect the self-governance gate against known architectural mutations."""

import json
import runpy
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
audit = runpy.run_path(str(ROOT / "scripts/check_architecture.py"))["audit"]


def test_production_architecture() -> None:
    assert audit(ROOT) == []


@pytest.fixture
def isolated(tmp_path: Path) -> Path:
    shutil.copytree(ROOT / "src", tmp_path / "src")
    shutil.copy(ROOT / "architecture.json", tmp_path / "architecture.json")
    return tmp_path


def test_unregistered_behaviour_fails(isolated: Path) -> None:
    path = isolated / "src/hephaestus/new.py"
    path.write_text("class Rogue:\n    def run(self) -> None: pass\n")
    assert any("Unregistered class" in error for error in audit(isolated))


def test_concrete_dependencies_fail(isolated: Path) -> None:
    path = isolated / "src/hephaestus/workflow.py"
    path.write_text(path.read_text().replace("team: TeamPort", "team: EngineeringTeam"))
    assert any("concrete dependency EngineeringTeam" in error for error in audit(isolated))


def test_contract_must_actually_be_used(isolated: Path) -> None:
    path = isolated / "src/hephaestus/workflow.py"
    path.write_text(path.read_text().replace("self.services.standards.check(", "print("))
    assert any("unused contract method check" in error for error in audit(isolated))


def test_method_size_and_arity_are_enforced(isolated: Path) -> None:
    path = isolated / "src/hephaestus/adapters.py"
    path.write_text(path.read_text().replace(
        "class PiAgent:\n", "class PiAgent:\n" + "    # padding\n" * 101).replace(
        "config: PiConfig, runner: ProcessRunner", "config: PiConfig, runner: ProcessRunner, x: int"))
    errors = audit(isolated)
    assert any("100 physical lines" in error for error in errors)
    assert any("two substantive parameters" in error for error in errors)


def test_stale_exception_fails(isolated: Path) -> None:
    path = isolated / "architecture.json"
    registry = json.loads(path.read_text())
    registry["exceptions"].append({"name": "domain.Gone", "reason": "gone", "methods": []})
    path.write_text(json.dumps(registry))
    assert any("Stale registry entry" in error for error in audit(isolated))


def test_value_exception_cannot_become_mutable(isolated: Path) -> None:
    path = isolated / "src/hephaestus/domain.py"
    path.write_text(path.read_text().replace("@dataclass(frozen=True)", "@dataclass", 1))
    assert any("domain.Assignment: exception is stale" in error for error in audit(isolated))


def test_unrelated_protocol_annotation_cannot_hide_untyped_consumer(isolated: Path) -> None:
    path = isolated / "src/hephaestus/workflow.py"
    source = path.read_text().replace("team: TeamPort", "team: object", 1)
    path.write_text(source)
    assert any("registered consumer boundary lacks exact Protocol type"
               in error for error in audit(isolated))


def test_standalone_functions_and_conditional_complexity(isolated: Path) -> None:
    path = isolated / "src/hephaestus/new.py"
    path.write_text(
        "def rogue(a: int, b: int, c: int) -> int:\n"
        "    if a: return 1\n"
        "    elif b: return 2\n"
        "    elif c: return 3\n"
        "    else: return 0\n")
    errors = audit(isolated)
    assert any("ENG-001" in error for error in errors)
    assert any("ENG-004" in error for error in errors)
    assert any("ENG-006" in error for error in errors)
