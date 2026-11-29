from pathlib import Path

import pytest

from hephaestus.collaboration import ENGINEERING_RULES, RoleReports
from hephaestus.domain import EngineeringError, Role
from hephaestus.policy import Policy
from hephaestus.standards import Standards, parse_contracts
from hephaestus.workspace import Workspace, manifest


@pytest.fixture
def workspace(tmp_path: Path) -> Workspace:
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests/test_existing.py").write_text("assert True")
    (tmp_path / "src").mkdir()
    return Workspace(tmp_path, Policy(("src/*",), ("tests/*",), ("src/locked.py",),
                                     (("true",),), ("true",), (1,), (), 3, 10))


def change(path: str, content: str = "x = 1") -> dict[str, object]:
    return {"files": [{"path": path, "content": content}]}


@pytest.mark.parametrize("name", ["tests/test_existing.py", "tests/test_new.py",
                                  "../escape.py", "src/locked.py", "src/conftest.py",
                                  "src/package.json", ".github/workflows/ci.yml"])
def test_developer_rejects_protected_paths(workspace: Workspace, name: str) -> None:
    before = manifest(workspace.root)
    with pytest.raises(EngineeringError):
        workspace.apply(Role.DEVELOPER, change(name))
    assert manifest(workspace.root) == before


def test_tester_can_only_add_tests(workspace: Workspace) -> None:
    workspace.apply(Role.TESTER, change("tests/test_new.py"))
    for name in ("tests/test_new.py", "tests/test_existing.py", "src/main.py"):
        with pytest.raises(EngineeringError):
            workspace.apply(Role.TESTER, change(name))


def test_reviewer_cannot_write(workspace: Workspace) -> None:
    with pytest.raises(EngineeringError):
        workspace.apply(Role.REVIEWER, change("src/main.py"))


def test_batch_authorized_before_any_write(workspace: Workspace) -> None:
    with pytest.raises(EngineeringError):
        workspace.apply(Role.DEVELOPER, {"files": [
            {"path": "src/main.py", "content": "x = 1"},
            {"path": "tests/test_existing.py", "content": "pass"}]})
    assert not (workspace.root / "src/main.py").exists()


def test_frozen_hash_detects_tampering(workspace: Workspace) -> None:
    frozen = workspace.freeze_tests()
    (workspace.root / "tests/test_existing.py").write_text("pass")
    with pytest.raises(EngineeringError):
        workspace.assert_frozen(frozen)


def test_contract_required_for_new_behaviour(tmp_path: Path) -> None:
    base, candidate = tmp_path / "base", tmp_path / "candidate"
    base.mkdir()
    candidate.mkdir()
    (candidate / "service.py").write_text("class Service:\n    def run(self) -> None: pass\n")
    with pytest.raises(EngineeringError, match="Missing"):
        Standards().check((base, candidate), (("service.py",), (), ()))


def test_contract_checks_consumer(tmp_path: Path) -> None:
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
    contracts = parse_contracts([{"implementation_file": "service.py",
        "implementation": "Service", "protocol_file": "service.py", "protocol": "Port",
        "consumer_file": "service.py", "consumer": "Consumer"}])
    Standards().check((base, candidate), (("service.py",), contracts, ()))
    path = candidate / "service.py"
    path.write_text(path.read_text().replace("return self.port.run()", "return 1"))
    with pytest.raises(EngineeringError, match="does not use injected Protocol"):
        Standards().check((base, candidate), (("service.py",), contracts, ()))
    path.write_text(path.read_text().replace("return 1", "return Service().run()"))
    with pytest.raises(EngineeringError, match="directly constructs concrete"):
        Standards().check((base, candidate), (("service.py",), contracts, ()))


def test_review_fails_closed() -> None:
    report = {"verdict": "approve", "findings": [], "solid": dict.fromkeys("SOLID", True),
              "polymorphism": True, "test_adequacy": True, "engineering_compliant": True,
              "evidence": dict.fromkeys([*"SOLID", "polymorphism", "tests", *ENGINEERING_RULES], "fixture evidence")}
    assert RoleReports().review_approved(report)
    assert not RoleReports().review_approved({**report, "findings": ["race"]})
    assert not RoleReports().review_approved({**report, "polymorphism": False})
    assert not RoleReports().review_approved({**report, "solid": {"S": True}})
    assert not RoleReports().review_approved({**report, "engineering_compliant": False})
    assert not RoleReports().review_approved({**report, "evidence": {"S": "only one rule"}})


@pytest.mark.parametrize("response", [
    {},
    {"files": []},
    {"files": [{"path": "src/main.py"}]},
    {"files": [{"path": "src/main.py", "content": 1}]},
    {"files": [{"path": "src/main.py", "content": "first"},
               {"path": "src/main.py", "content": "second"}]},
])
def test_invalid_proposal_is_rejected_atomically(
        workspace: Workspace, response: dict[str, object]) -> None:
    before = manifest(workspace.root)
    with pytest.raises(EngineeringError):
        workspace.apply(Role.DEVELOPER, response)
    assert manifest(workspace.root) == before


def test_governance_files_are_protected_under_broad_scope(tmp_path: Path) -> None:
    workspace = Workspace(tmp_path, Policy(("*",), ("tests/*",), (), (("true",),),
                                          ("true",), (1,), (), 3, 10))
    for name in ("architecture.json", "scripts/check_architecture.py",
                 "docs/ENGINEERING_STANDARDS.md"):
        with pytest.raises(EngineeringError, match="Protected path"):
            workspace.apply(Role.DEVELOPER, change(name))
        assert not (tmp_path / name).exists()


def test_symlink_cannot_redirect_replacement(workspace: Workspace, tmp_path: Path) -> None:
    outside = tmp_path.parent / "outside.txt"
    outside.write_text("unchanged")
    (workspace.root / "src/link.py").symlink_to(outside)
    with pytest.raises(EngineeringError, match="Symlink"):
        workspace.apply(Role.DEVELOPER, change("src/link.py"))
    assert outside.read_text() == "unchanged"


@pytest.mark.parametrize("raw", [None, [{}], ["invalid"]])
def test_architect_contracts_must_have_valid_schema(raw: object) -> None:
    with pytest.raises(EngineeringError):
        parse_contracts(raw)


def test_existing_class_size_limit(tmp_path: Path) -> None:
    base, candidate = tmp_path / "base", tmp_path / "candidate"
    base.mkdir()
    candidate.mkdir()
    (base / "service.py").write_text("class Service:\n    pass\n")
    (candidate / "service.py").write_text(
        "class Service:\n" + "".join(f"    field{i} = {i}\n" for i in range(101)))
    with pytest.raises(EngineeringError, match="Class exceeds 100 lines"):
        Standards().check((base, candidate), (("service.py",), (), ()))


@pytest.mark.parametrize(("code", "reason"), [
    ("class Private:\n    def _run(self) -> None: pass\n", "Missing new behavioural contract"),
    ("class Data: pass\n", "Missing new behavioural contract"),
    ("class Nested:\n    class Inner: pass\n", "Nested or duplicate classes"),
    ("class Bad:\n    def run(self, a: int, b: int, c: int) -> None: pass\n",
     "Too many substantive parameters"),
    ("class Bad:\n    def run(self, a): pass\n", "Missing type annotation"),
])
def test_candidate_standards_fail_closed(tmp_path: Path, code: str, reason: str) -> None:
    base, candidate = tmp_path / "base", tmp_path / "candidate"
    base.mkdir()
    candidate.mkdir()
    (candidate / "service.py").write_text(code)
    with pytest.raises(EngineeringError, match=reason):
        Standards().check((base, candidate), (("service.py",), (), ()))


def test_existing_protocol_cannot_be_redefined(tmp_path: Path) -> None:
    base, candidate = tmp_path / "base", tmp_path / "candidate"
    base.mkdir()
    candidate.mkdir()
    original = "from typing import Protocol\nclass Port(Protocol):\n    def run(self) -> int: ...\n"
    (base / "service.py").write_text(original)
    (candidate / "service.py").write_text(original.replace("-> int", "-> str"))
    with pytest.raises(EngineeringError, match="Existing Protocol changed"):
        Standards().check((base, candidate), (("service.py",), (), ()))


def test_duplicate_implementation_contract_rejected() -> None:
    contract = {"implementation_file": "src/a.py", "implementation": "A",
                "protocol_file": "src/a.py", "protocol": "Port",
                "consumer_file": "src/b.py", "consumer": "B"}
    with pytest.raises(EngineeringError, match="Duplicate implementation"):
        parse_contracts([contract, contract])


def test_existing_modified_class_needs_own_contract_or_exception(tmp_path: Path) -> None:
    base, candidate = tmp_path / "base", tmp_path / "candidate"
    base.mkdir()
    candidate.mkdir()
    (base / "service.py").write_text("class Legacy:\n    def run(self) -> int: return 1\n")
    (candidate / "service.py").write_text("class Legacy:\n    def run(self) -> int: return 2\n")
    with pytest.raises(EngineeringError, match="Missing modified behavioural contract"):
        Standards().check((base, candidate), (("service.py",), (), ()))
    Standards().check((base, candidate), (("service.py",), (), ("service.py:Legacy",)))


@pytest.mark.parametrize(("code", "reason"), [
    ("def work() -> None: pass\n", "ENG-001"),
    ("def work(a: int, b: int, c: int) -> None: pass\n", "ENG-004"),
    ("def work(a: Any) -> None: pass\n", "ENG-005"),
    ("def work(*args: int) -> None: pass\n", "ENG-004"),
    (("def work() -> None:\n    match 1:\n        case 1: pass\n"
      "        case 2: pass\n        case 3: pass\n        case _: pass\n"), "ENG-006"),
])
def test_target_rules_include_standalone_functions(
        tmp_path: Path, code: str, reason: str) -> None:
    base, candidate = tmp_path / "base", tmp_path / "candidate"
    base.mkdir()
    candidate.mkdir()
    (candidate / "service.py").write_text(code)
    with pytest.raises(EngineeringError, match=reason):
        Standards().check((base, candidate), (("service.py",), (), ()))
