import subprocess
from pathlib import Path

import pytest

from hephaestus.domain import Assignment, CommandResult, Role
from hephaestus.policy import Policy
from hephaestus.workflow import EngineeringTeam, Job, Workflow


class ScriptedAgent:
    def __init__(self, bad: bool = False) -> None:
        self.calls: list[Role] = []
        self.bad = bad

    def execute(self, assignment: Assignment) -> dict[str, object]:
        self.calls.append(assignment.role)
        match assignment.role:
            case Role.ARCHITECT:
                return {"design": "return 2", "contracts": []}
            case Role.TESTER:
                return {"rationale": "new behaviour", "files": [
                    {"path": "tests/test_new.py", "content": "assert True"}]}
            case Role.DEVELOPER:
                return {"files": [{"path": "tests/test_old.py" if self.bad else "src/value.py",
                                   "content": "value = 2"}]}
            case Role.REVIEWER:
                return {"verdict": "approve", "findings": [], "solid": dict.fromkeys("SOLID", True),
                        "polymorphism": True, "test_adequacy": True}
        raise AssertionError("Unexpected role")


class FakeVerifier:
    def execute(self, command: tuple[str, ...], workspace: Path) -> CommandResult:
        is_red = ((workspace / "tests/test_new.py").exists()
                  and (workspace / "src/value.py").read_text() != "value = 2")
        return CommandResult(int(is_red), "controlled result")


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "src").mkdir()
    (root / "tests").mkdir()
    (root / "src/value.py").write_text("value = 1")
    (root / "tests/test_old.py").write_text("assert True")
    for command in (["init"], ["add", "."], ["-c", "user.name=Test", "-c",
        "user.email=test@example.invalid", "commit", "-m", "baseline"]):
        subprocess.run(["git", *command], cwd=root, check=True, capture_output=True)
    return root


def job(repository: Path, output: Path) -> Job:
    return Job(repository, "HEAD", "new value", output,
               Policy(("src/*",), ("tests/*",), (), (("verify",),), ("red",), (1,), (), 2, 10))


def test_complete_workflow(repository: Path, tmp_path: Path) -> None:
    agent = ScriptedAgent()
    output = tmp_path / "output"
    assert Workflow(EngineeringTeam(agent, FakeVerifier())).run(job(repository, output)) == "accepted"
    assert agent.calls == [Role.ARCHITECT, Role.TESTER, Role.DEVELOPER, Role.REVIEWER]
    assert (output / "candidate/src/value.py").read_text() == "value = 2"
    assert (repository / "src/value.py").read_text() == "value = 1"


def test_rejected_test_edits_are_bounded(repository: Path, tmp_path: Path) -> None:
    agent = ScriptedAgent(bad=True)
    output = tmp_path / "output"
    assert Workflow(EngineeringTeam(agent, FakeVerifier())).run(job(repository, output)) == "blocked"
    assert agent.calls.count(Role.DEVELOPER) == 2
    assert Role.REVIEWER not in agent.calls
    assert (output / "candidate/tests/test_old.py").read_text() == "assert True"
