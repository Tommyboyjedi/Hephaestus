import json
import subprocess
import sys
from pathlib import Path

import pytest

from hephaestus.adapters import LocalVerifier, PiAgent, PiConfig, PiServices, SubprocessRunner
from hephaestus.domain import Assignment, EngineeringError, ProcessOutput, ProcessSpec, Role
from hephaestus.prompts import PromptRenderer, PromptText
from hephaestus.report_codec import PayloadParser, ReportCodec
from hephaestus.reports import Escalation


class StubRunner:
    def __init__(self, output: ProcessOutput) -> None:
        self.output = output
        self.request: ProcessSpec | None = None

    def execute(self, spec: ProcessSpec) -> ProcessOutput:
        self.request = spec
        return self.output


class TestAdapters:
    @pytest.mark.parametrize("role", list(Role))
    def test_role_adapter_is_independent(self, tmp_path: Path, role: Role) -> None:
        runner = StubRunner(ProcessOutput(0, '{"blocked":"ok"}', "diagnostic"))
        agent = PiAgent(PiConfig("pi", "bridge", "maxi", 30, tmp_path, ("isolate",)), PiServices(runner, ReportCodec(PayloadParser()), PromptRenderer(PromptText())))
        artifact = tmp_path / "result.raw"
        assert agent.execute(Assignment(role, tmp_path, "task", artifact)) == Escalation("operator", "ok", True)
        request = runner.request
        assert request is not None
        assert request.argv[:2] == ("isolate", "pi")
        assert "--no-session" in request.argv
        assert "--no-extensions" in request.argv
        assert "--no-mcp" in request.argv
        assert request.argv[request.argv.index("--tools") + 1] == "read,grep,find,ls"
        assert request.argv[request.argv.index("--provider") + 1] == "bridge"
        assert request.stdin == "task"
        assert artifact.with_suffix(".system").read_text() in request.argv
        assert artifact.with_suffix(".stderr").read_text() == "diagnostic"
        assert json.loads(artifact.read_text()) == {"blocked": "ok"}

    @pytest.mark.parametrize(("output", "message"), [
        (ProcessOutput(1, "", "error"), "PI failed"),
        (ProcessOutput(0, "not json", ""), "strict JSON"),
        (ProcessOutput(0, "[]", ""), "nonobject"),
    ])
    def test_bad_pi_output_fails_closed(self, tmp_path: Path, output: ProcessOutput, message: str) -> None:
        agent = PiAgent(PiConfig("pi", "bridge", "maxi", 30, tmp_path), PiServices(
            StubRunner(output), ReportCodec(PayloadParser()), PromptRenderer(PromptText())))
        with pytest.raises(EngineeringError, match=message):
            agent.execute(Assignment(Role.DEVELOPER, tmp_path, "task", tmp_path / "result.raw"))

    def test_process_and_verifier_contract(self, tmp_path: Path) -> None:
        runner = SubprocessRunner()
        command = (sys.executable, "-c", "import sys; print(sys.stdin.read()); print('e', file=sys.stderr)")
        output = runner.execute(ProcessSpec(command, tmp_path, 10, "hello"))
        assert (output.code, output.stdout.strip(), output.stderr.strip()) == (0, "hello", "e")
        verifier = LocalVerifier(((), 10), runner)
        result = verifier.execute((sys.executable, "-c", "raise SystemExit(4)"), tmp_path)
        assert result.code == 4

    def test_process_timeout(self, tmp_path: Path) -> None:
        with pytest.raises(subprocess.TimeoutExpired):
            SubprocessRunner().execute(ProcessSpec(
                (sys.executable, "-c", "import time; time.sleep(20)"), tmp_path, 1))

    def test_verifier_combines_stderr_and_preserves_prefix(self, tmp_path: Path) -> None:
        runner = StubRunner(ProcessOutput(3, "out", "err"))
        result = LocalVerifier((("isolate",), 5), runner).execute(("test",), tmp_path)
        assert (result.code, result.output) == (3, "out\nerr")
        assert runner.request is not None
        assert runner.request.argv == ("isolate", "test")
