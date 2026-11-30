from pathlib import Path

import pytest

from hephaestus.adapters.payload_parser import PayloadParser
from hephaestus.adapters.pi_agent import PiAgent
from hephaestus.adapters.report_codec import ReportCodec
from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.configuration.pi_config import PiConfig
from hephaestus.configuration.prompt_text import PromptText
from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.engineering.pi_services import PiServices
from hephaestus.data_classes.repository.context_settings import ContextSettings
from hephaestus.data_classes.verification.process_output import ProcessOutput
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.services.file_inventory import FileInventory
from hephaestus.services.prompt_renderer import PromptRenderer
from hephaestus.services.repository_context_builder import RepositoryContextBuilder
from hephaestus.services.repository_index import RepositoryIndex
from hephaestus.validators.provider_extension import ProviderExtension
from tests.adapters.stub_runner import StubRunner


class TestPiOutputContract:
    @pytest.mark.parametrize("raw", [
        'Narration\n```json\n{"blocked":"one"}\n```\n```json\n{"blocked":"two"}\n```\n{"blocked":"three"}',
        '{"blocked":"one"}\n{"blocked":"two"}',
        '{"design":"x","contracts":[],"source_paths":[],"invariants":[],"acceptance":[],"contracts_detail":[]}',
    ])
    def test_invalid_multi_object_or_extra_field_is_never_salvaged(self, tmp_path: Path, raw: str) -> None:
        view = tmp_path / "view"
        view.mkdir()
        (view / "report.py").write_text("class Report: pass")
        runner = StubRunner(ProcessOutput(0, raw, ""))
        agent = self._agent(view, runner)
        artifact = tmp_path / "result.raw"
        with pytest.raises(EngineeringError):
            agent.execute(Assignment(Role.ARCHITECT, view, "task", artifact, "design"))
        assert artifact.with_suffix(".attempt-1.raw").read_text() == raw
        assert artifact.with_suffix(".attempt-2.raw").read_text() == raw
        assert "Failure diagnostic" in artifact.with_suffix(".attempt-2.invocation").read_text()
        assert runner.request is not None
        assert "--no-tools" in runner.request.argv
        assert "never test_scope" in artifact.with_suffix(".system").read_text()

    def test_large_repository_uses_same_controlled_protocol(self, tmp_path: Path) -> None:
        view = tmp_path / "view"
        view.mkdir()
        (view / "large.txt").write_text("x" * 65_000)
        runner = StubRunner(ProcessOutput(0, '{"blocked":"fixture"}', ""))
        self._agent(view, runner).execute(Assignment(Role.ARCHITECT, view, "task", tmp_path / "result.raw"))
        assert runner.request is not None
        argv = runner.request.argv
        assert "--no-tools" in argv and "--tools" not in argv
        assert "context_request" in runner.request.stdin
        assert '"next_offset": 4000' in runner.request.stdin
        assert "x" * 65_000 not in runner.request.stdin

    def _agent(self, view: Path, runner: StubRunner) -> PiAgent:
        return PiAgent(PiConfig("pi", "bridge", "maxi", 30, view), PiServices(
            runner, ReportCodec(PayloadParser()), PromptRenderer(PromptText()), ProviderExtension(),
            RepositoryContextBuilder(ContextSettings(EngineeringLimits(), FileInventory(), RepositoryIndex(EngineeringLimits())))))
