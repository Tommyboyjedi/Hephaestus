import json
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
from hephaestus.data_classes.reports.escalation import Escalation
from hephaestus.data_classes.repository.context_settings import ContextSettings
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.services.file_inventory import FileInventory
from hephaestus.services.prompt_renderer import PromptRenderer
from hephaestus.services.repository_context_builder import RepositoryContextBuilder
from hephaestus.services.repository_index import RepositoryIndex
from hephaestus.validators.provider_extension import ProviderExtension
from tests.adapters.retrying_runner import RetryingRunner


class TestPiRetry:
    @pytest.mark.parametrize("budget", [1, 2])
    def test_transient_invocation_failure_retries_once_and_preserves_artifacts(
            self, tmp_path: Path, budget: int) -> None:
        runner = RetryingRunner()
        agent = PiAgent(PiConfig("pi", "bridge", "maxi", 30, tmp_path, total_calls=budget),
                        PiServices(runner, ReportCodec(PayloadParser()), PromptRenderer(PromptText()), ProviderExtension(),
                        RepositoryContextBuilder(ContextSettings(EngineeringLimits(), FileInventory(), RepositoryIndex(EngineeringLimits())))))
        artifact = tmp_path / "result.raw"
        assignment = Assignment(Role.DEVELOPER, tmp_path, "task", artifact)
        if budget == 1:
            with pytest.raises(EngineeringError, match="Total PI call budget exhausted"):
                agent.execute(assignment)
        else:
            assert agent.execute(assignment) == Escalation("operator", "requires decision", True)
        assert runner.calls == budget
        metrics = [json.loads(p.read_text()) for p in sorted(tmp_path.glob("*.call-*.metrics.json"))]
        assert len(metrics) == budget
        assert metrics[0]["exit_code"] == 1
        assert all(m["configured_model"] == "maxi" and m["tokens"] is None for m in metrics)
        assert all(m["elapsed_seconds"] >= 0 and m["role"] == "developer" for m in metrics)
        assert "transient bridge failure" in artifact.with_suffix(".attempt-1.stderr").read_text()
        assert artifact.with_suffix(".attempt-1.failure").exists()
