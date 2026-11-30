from pathlib import Path

from hephaestus.adapters.payload_parser import PayloadParser
from hephaestus.adapters.pi_agent import PiAgent
from hephaestus.adapters.report_codec import ReportCodec
from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.configuration.pi_config import PiConfig
from hephaestus.configuration.prompt_text import PromptText
from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.engineering.pi_services import PiServices
from hephaestus.data_classes.reports.escalation import Escalation
from hephaestus.data_classes.repository.context_settings import ContextSettings
from hephaestus.enums.role import Role
from hephaestus.services.file_inventory import FileInventory
from hephaestus.services.prompt_renderer import PromptRenderer
from hephaestus.services.repository_context_builder import RepositoryContextBuilder
from hephaestus.services.repository_index import RepositoryIndex
from hephaestus.validators.provider_extension import ProviderExtension
from tests.adapters.retrying_runner import RetryingRunner


class TestPiRetry:
    def test_transient_invocation_failure_retries_once_and_preserves_artifacts(self, tmp_path: Path) -> None:
        runner = RetryingRunner()
        agent = PiAgent(PiConfig("pi", "bridge", "maxi", 30, tmp_path),
                        PiServices(runner, ReportCodec(PayloadParser()), PromptRenderer(PromptText()), ProviderExtension(),
                        RepositoryContextBuilder(ContextSettings(EngineeringLimits(), FileInventory(), RepositoryIndex(EngineeringLimits())))))
        artifact = tmp_path / "result.raw"
        assert agent.execute(Assignment(Role.DEVELOPER, tmp_path, "task", artifact)) == (
            Escalation("operator", "requires decision", True))
        assert runner.calls == 2
        assert "transient bridge failure" in artifact.with_suffix(".attempt-1.stderr").read_text()
        assert artifact.with_suffix(".attempt-1.failure").exists()
