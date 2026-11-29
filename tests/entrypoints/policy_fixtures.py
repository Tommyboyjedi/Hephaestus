import sys
from pathlib import Path

import pytest

from tests.entrypoints.policy_defaults import PolicyDefaults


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
