import json
from pathlib import Path

import pytest

from hephaestus.collaboration import RoleReports
from hephaestus.configuration import EngineeringLimits
from hephaestus.domain import Contract, EngineeringError, Role
from hephaestus.inventory import FileInventory
from hephaestus.policy import Policy
from hephaestus.ports import StandardsRequest
from hephaestus.report_codec import PayloadParser, ReportCodec
from hephaestus.reports import ArchitectPlan, FileChange, FileProposal, ReviewCriteria
from hephaestus.standards import ContractInspection, Standards
from hephaestus.syntax_rules import SyntaxInspector
from hephaestus.workspace import Workspace, WorkspaceSettings


class FixtureReports:
    @staticmethod
    def contracts(serialized: str) -> tuple[Contract, ...]:
        report = ReportCodec(PayloadParser()).decode(json.dumps({
            "design": "fixture", "contracts": json.loads(serialized), "source_paths": ["service.py"],
            "invariants": ["fixture"], "acceptance": ["fixture"]}))
        assert isinstance(report, ArchitectPlan)
        return report.contracts

    @staticmethod
    def approved(serialized: str) -> bool:
        try:
            return RoleReports(ReviewCriteria()).review_approved(
                ReportCodec(PayloadParser()).decode(serialized))
        except EngineeringError:
            return False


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


class TestControls1:
    @pytest.fixture
    def workspace(self, tmp_path: Path) -> Workspace:
        return ControlFixtures.workspace(tmp_path)

    @pytest.mark.parametrize("name", ["tests/test_existing.py", "tests/test_new.py",
                                      "../escape.py", "src/locked.py", "src/conftest.py",
                                      "src/package.json", ".github/workflows/ci.yml"])
    def test_developer_rejects_protected_paths(self, workspace: Workspace, name: str) -> None:
        before = FileInventory().scan(workspace.root)
        with pytest.raises(EngineeringError):
            workspace.apply(Role.DEVELOPER, ControlFixtures.change(name))
        assert FileInventory().scan(workspace.root) == before

    def test_tester_can_only_add_tests(self, workspace: Workspace) -> None:
        workspace.apply(Role.TESTER, ControlFixtures.change("tests/test_new.py"))
        for name in ("tests/test_new.py", "tests/test_existing.py", "src/main.py"):
            with pytest.raises(EngineeringError):
                workspace.apply(Role.TESTER, ControlFixtures.change(name))

    def test_reviewer_cannot_write(self, workspace: Workspace) -> None:
        with pytest.raises(EngineeringError):
            workspace.apply(Role.REVIEWER, ControlFixtures.change("src/main.py"))

    def test_batch_authorized_before_any_write(self, workspace: Workspace) -> None:
        with pytest.raises(EngineeringError):
            workspace.apply(Role.DEVELOPER, FileProposal("fixture", (
                FileChange("src/main.py", "x = 1"), FileChange("tests/test_existing.py", "pass")), "summary"))
        assert not (workspace.root / "src/main.py").exists()

    def test_frozen_hash_detects_tampering(self, workspace: Workspace) -> None:
        frozen = workspace.freeze_tests()
        (workspace.root / "tests/test_existing.py").write_text("pass")
        with pytest.raises(EngineeringError):
            workspace.assert_frozen(frozen)

    def test_contract_required_for_new_behaviour(self, tmp_path: Path) -> None:
        base, candidate = tmp_path / "base", tmp_path / "candidate"
        base.mkdir()
        candidate.mkdir()
        (candidate / "service.py").write_text("class Service:\n    def run(self) -> None: pass\n")
        with pytest.raises(EngineeringError, match="Missing"):
            Standards(SyntaxInspector(EngineeringLimits()), ContractInspection()).check(
                StandardsRequest(base, candidate, ("service.py",), (), ()))

    def test_contract_checks_consumer(self, tmp_path: Path) -> None:
        base, candidate = tmp_path / "base", tmp_path / "candidate"
        base.mkdir()
        candidate.mkdir()
        (candidate / "service.py").write_text(
            "from typing import Protocol\nclass Port(Protocol):\n"
            "    def run(self) -> None: ...\nclass Service:\n    def run(self) -> None: pass\n"
            "class Consumer:\n    def __init__(self, port: Port) -> None: self.port = port\n"
            "    def execute(self) -> None: return self.port.run()\n")
        (base / "service.py").write_text(
            "class Consumer:\n    def __init__(self, port: Port) -> None: self.port = port\n"
            "    def execute(self) -> None: return self.port.run()\n")
        contracts = FixtureReports.contracts(json.dumps([{"implementation_file": "service.py",
            "implementation": "Service", "protocol_file": "service.py", "protocol": "Port",
            "consumer_file": "service.py", "consumer": "Consumer"}]))
        Standards(SyntaxInspector(EngineeringLimits()), ContractInspection()).check(
                StandardsRequest(base, candidate, ("service.py",), contracts, ()))
        path = candidate / "service.py"
        path.write_text(path.read_text().replace("return self.port.run()", "return 1"))
        with pytest.raises(EngineeringError, match="does not use injected Protocol"):
            Standards(SyntaxInspector(EngineeringLimits()), ContractInspection()).check(
                StandardsRequest(base, candidate, ("service.py",), contracts, ()))
        path.write_text(path.read_text().replace("return 1", "return Service().run()"))
        with pytest.raises(EngineeringError, match="directly constructs concrete"):
            Standards(SyntaxInspector(EngineeringLimits()), ContractInspection()).check(
                StandardsRequest(base, candidate, ("service.py",), contracts, ()))

    def test_review_fails_closed(self) -> None:
        report = {"verdict": "approve", "findings": [], "solid": dict.fromkeys("SOLID", True),
                  "polymorphism": True, "test_adequacy": True, "engineering_compliant": True,
                  "evidence": dict.fromkeys([*"SOLID", "polymorphism", "tests", *ReviewCriteria().engineering_rules], "fixture evidence")}
        assert FixtureReports.approved(json.dumps(report))
        assert not FixtureReports.approved(json.dumps({**report, "findings": ["race"]}))
        assert not FixtureReports.approved(json.dumps({**report, "polymorphism": False}))
        assert not FixtureReports.approved(json.dumps({**report, "solid": {"S": True}}))
        assert not FixtureReports.approved(json.dumps({**report, "engineering_compliant": False}))
        assert not FixtureReports.approved(json.dumps({**report, "evidence": {"S": "only one rule"}}))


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
            Standards(SyntaxInspector(EngineeringLimits()), ContractInspection()).check(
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
            Standards(SyntaxInspector(EngineeringLimits()), ContractInspection()).check(
                StandardsRequest(base, candidate, ("service.py",), (), ()))

    def test_existing_protocol_cannot_be_redefined(self, tmp_path: Path) -> None:
        base, candidate = tmp_path / "base", tmp_path / "candidate"
        base.mkdir()
        candidate.mkdir()
        original = "from typing import Protocol\nclass Port(Protocol):\n    def run(self) -> int: ...\n"
        (base / "service.py").write_text(original)
        (candidate / "service.py").write_text(original.replace("-> int", "-> str"))
        with pytest.raises(EngineeringError, match="Existing Protocol changed"):
            Standards(SyntaxInspector(EngineeringLimits()), ContractInspection()).check(
                StandardsRequest(base, candidate, ("service.py",), (), ()))


class TestControls3:
    def test_duplicate_implementation_contract_rejected(self) -> None:
        contract = {"implementation_file": "src/a.py", "implementation": "A",
                    "protocol_file": "src/a.py", "protocol": "Port",
                    "consumer_file": "src/b.py", "consumer": "B"}
        with pytest.raises(EngineeringError, match="Duplicate implementation"):
            FixtureReports.contracts(json.dumps([contract, contract]))

    def test_existing_modified_class_needs_own_contract_or_exception(self, tmp_path: Path) -> None:
        base, candidate = tmp_path / "base", tmp_path / "candidate"
        base.mkdir()
        candidate.mkdir()
        (base / "service.py").write_text("class Legacy:\n    def run(self) -> int: return 1\n")
        (candidate / "service.py").write_text("class Legacy:\n    def run(self) -> int: return 2\n")
        with pytest.raises(EngineeringError, match="Missing modified behavioural contract"):
            Standards(SyntaxInspector(EngineeringLimits()), ContractInspection()).check(
                StandardsRequest(base, candidate, ("service.py",), (), ()))
        Standards(SyntaxInspector(EngineeringLimits()), ContractInspection()).check(
            StandardsRequest(base, candidate, ("service.py",), (), ("service.py:Legacy",)))

    @pytest.mark.parametrize(("code", "reason"), [
        ("def work() -> None: pass\n", "ENG-001"),
        ("def work(a: int, b: int, c: int) -> None: pass\n", "ENG-004"),
        ("def work(a: Any) -> None: pass\n", "ENG-005"),
        ("def work(*args: int) -> None: pass\n", "ENG-004"),
        (("def work() -> None:\n    match 1:\n        case 1: pass\n"
          "        case 2: pass\n        case 3: pass\n        case _: pass\n"), "ENG-006"),
    ])
    def test_target_rules_include_standalone_functions(self,
            tmp_path: Path, code: str, reason: str) -> None:
        base, candidate = tmp_path / "base", tmp_path / "candidate"
        base.mkdir()
        candidate.mkdir()
        (candidate / "service.py").write_text(code)
        with pytest.raises(EngineeringError, match=reason):
            Standards(SyntaxInspector(EngineeringLimits()), ContractInspection()).check(
                StandardsRequest(base, candidate, ("service.py",), (), ()))
