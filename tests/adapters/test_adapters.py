import json
import subprocess
import sys
from pathlib import Path

import pytest

from hephaestus.adapters.local_verifier import LocalVerifier
from hephaestus.adapters.payload_parser import PayloadParser
from hephaestus.adapters.pi_agent import PiAgent
from hephaestus.adapters.report_codec import ReportCodec
from hephaestus.adapters.subprocess_runner import SubprocessRunner
from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.configuration.pi_config import PiConfig
from hephaestus.configuration.prompt_text import PromptText
from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.engineering.pi_services import PiServices
from hephaestus.data_classes.reports.escalation import Escalation
from hephaestus.data_classes.repository.context_settings import ContextSettings
from hephaestus.data_classes.verification.process_output import ProcessOutput
from hephaestus.data_classes.verification.process_spec import ProcessSpec
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.services.file_inventory import FileInventory
from hephaestus.services.prompt_renderer import PromptRenderer
from hephaestus.services.repository_context_builder import RepositoryContextBuilder
from hephaestus.services.repository_index import RepositoryIndex
from hephaestus.validators.provider_extension import ProviderExtension
from tests.adapters.stub_runner import StubRunner


class TestAdapters:
    @pytest.mark.parametrize("role", list(Role))
    def test_role_adapter_is_independent(self, tmp_path: Path, role: Role) -> None:
        runner = StubRunner(ProcessOutput(0, '{"blocked":"ok"}', "diagnostic"))
        agent = PiAgent(PiConfig("pi", "bridge", "maxi", 30, tmp_path, ("isolate",)), PiServices(runner, ReportCodec(PayloadParser()), PromptRenderer(PromptText()), ProviderExtension(),
                        RepositoryContextBuilder(ContextSettings(EngineeringLimits(), FileInventory(), RepositoryIndex(EngineeringLimits())))))
        artifact = tmp_path / "result.raw"
        assert agent.execute(Assignment(role, tmp_path, "task", artifact)) == Escalation("operator", "ok", True)
        request = runner.request
        assert request is not None
        assert request.argv[:2] == ("isolate", "pi")
        assert "--no-session" in request.argv
        assert "--no-extensions" in request.argv
        assert "--no-mcp" in request.argv
        assert "--no-tools" in request.argv and "--tools" not in request.argv
        assert request.argv[request.argv.index("--provider") + 1] == "bridge"
        assert request.stdin.startswith("task\n\n")
        assert "Repository evidence follows" in request.stdin
        system = artifact.with_suffix(".system").read_text()
        assert system in request.argv
        if role == Role.SPECIFICATOR:
            assert "business-behaviour analyst" in system
            assert "SOLID" not in system and "source_paths" not in system
        assert artifact.with_suffix(".stderr").read_text() == "diagnostic"
        assert json.loads(artifact.read_text()) == {"blocked": "ok"}

    @pytest.mark.parametrize(("output", "message"), [
        (ProcessOutput(1, "", "error"), "PI failed"),
        (ProcessOutput(0, "not json", ""), "strict JSON"),
        (ProcessOutput(0, "[]", ""), "nonobject"),
    ])
    def test_bad_pi_output_fails_closed(self, tmp_path: Path, output: ProcessOutput, message: str) -> None:
        agent = PiAgent(PiConfig("pi", "bridge", "maxi", 30, tmp_path), PiServices(
            StubRunner(output), ReportCodec(PayloadParser()), PromptRenderer(PromptText()), ProviderExtension(),
                        RepositoryContextBuilder(ContextSettings(EngineeringLimits(), FileInventory(), RepositoryIndex(EngineeringLimits())))))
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
