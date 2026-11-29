import json
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

from hephaestus.composition import Composition
from hephaestus.domain import EngineeringError
from hephaestus.policy import Policy
from hephaestus.ports import Job


@dataclass(frozen=True)
class PolicyDefaults:
    text: str = """source = ["src/*"]
tests = ["tests/*"]
verify = [["true"]]
red = ["false"]
"""


class StubWorkflow:
    def __init__(self, result: str) -> None:
        self.result = result
        self.job: Job | None = None

    def run(self, job: Job) -> str:
        self.job = job
        return self.result


class PolicyFixtures:
    @staticmethod
    def invocation(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
        policy = tmp_path / "policy.toml"
        policy.write_text(PolicyDefaults().text)
        task = tmp_path / "task.md"
        task.write_text("test")
        runtime = tmp_path / "runtime.toml"
        runtime.write_text('provider = "bridge"\nmodel = "maxi"\nconfirmed_shared_bridge = true\n'
                           f'agent_dir = "{tmp_path}"\n')
        monkeypatch.setattr(sys, "argv", ["hephaestus", "run", "--repository", str(tmp_path),
            "--revision", "HEAD", "--task", str(task), "--policy", str(policy),
            "--runtime", str(runtime), "--output", str(tmp_path / "out"), "--allow-unsandboxed"])
        return runtime


class TestPolicyCli:
    @pytest.fixture
    def invocation(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
        return PolicyFixtures.invocation(tmp_path, monkeypatch)

    def test_policy_defaults(self, tmp_path: Path) -> None:
        path = tmp_path / "policy.toml"
        path.write_text(PolicyDefaults().text)
        policy = Policy.load(path)
        assert policy.max_attempts == 3
        assert policy.timeout == 900
        assert policy.red_codes == (1,)
        assert policy.verify == (("true",),)

    @pytest.mark.parametrize("content", [
        PolicyDefaults().text.replace('verify = [["true"]]', "verify = []"),
        PolicyDefaults().text.replace('verify = [["true"]]', 'verify = "true"'),
        PolicyDefaults().text.replace('verify = [["true"]]', "verify = [[]]"),
        PolicyDefaults().text.replace('red = ["false"]', "red = []"),
        PolicyDefaults().text + "red_codes = []\n",
        PolicyDefaults().text + "red_codes = [true]\n",
        PolicyDefaults().text + "red_codes = [0]\n",
        PolicyDefaults().text + "max_attempts = 0\n",
        PolicyDefaults().text + "max_attempts = true\n",
        PolicyDefaults().text + "timeout = 0\n",
        PolicyDefaults().text + "timeout = 9999\n",
        PolicyDefaults().text.replace('source = ["src/*"]', "source = []"),
        PolicyDefaults().text.replace('tests = ["tests/*"]', "tests = []"),
    ])
    def test_bad_policy_is_rejected(self, tmp_path: Path, content: str) -> None:
        path = tmp_path / "policy.toml"
        path.write_text(content)
        with pytest.raises(EngineeringError):
            Policy.load(path)

    @pytest.mark.parametrize("value", [None, "x", ["x", 1], [""]])
    def test_invalid_string_array(self, value: object) -> None:
        with pytest.raises(EngineeringError):
            Policy.strings(value)

    @pytest.mark.parametrize("value", ["", "/tmp/file", "a\\b", "a\x00b", "a/./b", "a//b"])
    def test_invalid_path(self, value: str) -> None:
        with pytest.raises(EngineeringError):
            Policy.safe_path(value)

    @pytest.mark.parametrize(("status", "code"), [("accepted", 0), ("blocked", 1)])
    def test_cli_workflow_port(self, invocation: Path, monkeypatch: pytest.MonkeyPatch,
                               capsys: pytest.CaptureFixture[str], status: str, code: int) -> None:
        stub = StubWorkflow(status)
        monkeypatch.setattr(Composition, "compose", lambda *_: stub)
        assert Composition.main() == code
        assert stub.job is not None
        assert stub.job.task == "test"
        assert json.loads(capsys.readouterr().out)["status"] == status

    def test_cli_requires_isolation(self, invocation: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(sys, "argv", sys.argv[:-1])
        assert Composition.main() == 2

    @pytest.mark.parametrize(("old", "new"), [
        ("confirmed_shared_bridge = true", "confirmed_shared_bridge = false"),
        ('provider = "bridge"', 'provider = ""'),
        ('model = "maxi"', "model = 42"),
    ])
    def test_cli_fails_closed(self, invocation: Path, old: str, new: str) -> None:
        invocation.write_text(invocation.read_text().replace(old, new))
        assert Composition.main() == 2

    def test_cli_invalid_agent_directory(self, invocation: Path) -> None:
        invocation.write_text(invocation.read_text().replace(
            f'agent_dir = "{invocation.parent}"', f'agent_dir = "{invocation}"'))
        assert Composition.main() == 2

    def test_policy_authority_is_explicit_and_relative(self, tmp_path: Path) -> None:
        path = tmp_path / "policy.toml"
        path.write_text(PolicyDefaults().text + 'authority = ["docs/standards.md"]\n')
        assert Policy.load(path).authority == ("docs/standards.md",)
        path.write_text(PolicyDefaults().text + 'authority = ["../outside.md"]\n')
        with pytest.raises(EngineeringError, match="Invalid relative path"):
            Policy.load(path)
