import json
from pathlib import Path

import pytest

from hephaestus.adapters.payload_parser import PayloadParser
from hephaestus.adapters.report_codec import ReportCodec
from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.engineering.standards_request import StandardsRequest
from hephaestus.data_classes.engineering.workspace_settings import WorkspaceSettings
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from hephaestus.services.file_inventory import FileInventory
from hephaestus.services.workspace import Workspace
from hephaestus.validators.contract_inspection import ContractInspection
from hephaestus.validators.standards import Standards
from tests.validators.control_fixtures import ControlFixtures
from tests.validators.fixture_reports import FixtureReports


class TestControls2:
    @pytest.fixture
    def workspace(self, tmp_path: Path) -> Workspace:
        return ControlFixtures.workspace(tmp_path)

    @pytest.mark.parametrize("response", [json.dumps(item) for item in [
        {},
        {"files": []},
        {"files": [{"path": "src/main.py"}]},
        {"files": [{"path": "src/main.py", "content": 1}]},
        {"files": [{"path": "src/main.py", "content": "first"},
                   {"path": "src/main.py", "content": "second"}]},
    ]])
    def test_invalid_proposal_is_rejected_atomically(self,
            workspace: Workspace, response: str) -> None:
        before = FileInventory().scan(workspace.root)
        with pytest.raises(EngineeringError):
            raw = {"summary": "fixture", **json.loads(response)}
            parsed = ReportCodec(PayloadParser()).decode(json.dumps(raw))
            assert isinstance(parsed, FileProposal)
            workspace.apply(Role.DEVELOPER, parsed)
        assert FileInventory().scan(workspace.root) == before

    def test_governance_files_are_protected_under_broad_scope(self, tmp_path: Path) -> None:
        workspace = Workspace(tmp_path, WorkspaceSettings(Policy(("*",), ("tests/*",), (),
            (("true",),), ("true",), (1,), (), 3, 10), FileInventory()))
        for name in ("architecture.json", "scripts/check_architecture.py",
                     "docs/ENGINEERING_STANDARDS.md"):
            with pytest.raises(EngineeringError, match="Protected path"):
                workspace.apply(Role.DEVELOPER, ControlFixtures.change(name))
            assert not (tmp_path / name).exists()

    def test_symlink_cannot_redirect_replacement(self, workspace: Workspace, tmp_path: Path) -> None:
        outside = tmp_path.parent / "outside.txt"
        outside.write_text("unchanged")
        (workspace.root / "src/link.py").symlink_to(outside)
        with pytest.raises(EngineeringError, match="Symlink"):
            workspace.apply(Role.DEVELOPER, ControlFixtures.change("src/link.py"))
        assert outside.read_text() == "unchanged"

    @pytest.mark.parametrize("raw", ["null", "[{}]", '["invalid"]'])
    def test_architect_contracts_must_have_valid_schema(self, raw: str) -> None:
        with pytest.raises(EngineeringError):
            FixtureReports.contracts(raw)

    def test_existing_class_size_limit(self, tmp_path: Path) -> None:
        base, candidate = tmp_path / "base", tmp_path / "candidate"
        base.mkdir()
        candidate.mkdir()
        (base / "service.py").write_text("class Service:\n    pass\n")
        (candidate / "service.py").write_text(
            "class Service:\n" + "".join(f"    field{i} = {i}\n" for i in range(101)))
        with pytest.raises(EngineeringError, match="Class exceeds 100 lines"):
            Standards(Composition().syntax(), ContractInspection()).check(
                StandardsRequest(base, candidate, ("service.py",), (), ()))

    @pytest.mark.parametrize(("code", "reason"), [
        ("class Private:\n    def _run(self) -> None: pass\n", "Missing new behavioural contract"),
        ("class Data: pass\n", "Missing new behavioural contract"),
        ("class Nested:\n    class Inner: pass\n", "Nested or duplicate classes"),
        ("class Bad:\n    def run(self, a: int, b: int, c: int) -> None: pass\n",
         "Too many substantive parameters"),
        ("class Bad:\n    def run(self, a): pass\n", "Missing type annotation"),
    ])
    def test_candidate_standards_fail_closed(self, tmp_path: Path, code: str, reason: str) -> None:
        base, candidate = tmp_path / "base", tmp_path / "candidate"
        base.mkdir()
        candidate.mkdir()
        (candidate / "service.py").write_text(code)
        with pytest.raises(EngineeringError, match=reason):
            Standards(Composition().syntax(), ContractInspection()).check(
                StandardsRequest(base, candidate, ("service.py",), (), ()))

    def test_existing_protocol_cannot_be_redefined(self, tmp_path: Path) -> None:
        base, candidate = tmp_path / "base", tmp_path / "candidate"
        base.mkdir()
        candidate.mkdir()
        original = "from typing import Protocol\nclass Port(Protocol):\n    def run(self) -> int: ...\n"
        (base / "service.py").write_text(original)
        (candidate / "service.py").write_text(original.replace("-> int", "-> str"))
        with pytest.raises(EngineeringError, match="Existing Protocol changed"):
            Standards(Composition().syntax(), ContractInspection()).check(
                StandardsRequest(base, candidate, ("service.py",), (), ()))
