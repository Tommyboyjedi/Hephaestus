import hashlib
from pathlib import Path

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
from hephaestus.services.file_inventory import FileInventory
from hephaestus.services.prompt_renderer import PromptRenderer
from hephaestus.services.repository_context_builder import RepositoryContextBuilder
from hephaestus.services.repository_index import RepositoryIndex
from hephaestus.validators.provider_extension import ProviderExtension
from tests.adapters.stub_runner import StubRunner


class TestPiExtension:
    def test_exact_argv_retains_discovery_restrictions(self, tmp_path: Path) -> None:
        path = tmp_path / "rackai.ts"
        path.write_text("approved")
        config = PiConfig("pi", "rackai", "maxi-brain", 30, tmp_path, ("isolate",),
                          provider_extension=str(path),
                          provider_extension_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        runner = StubRunner(ProcessOutput(0, '{"blocked":"fixture"}', ""))
        agent = PiAgent(config, PiServices(runner, ReportCodec(PayloadParser()),
                        PromptRenderer(PromptText()), ProviderExtension(),
                        RepositoryContextBuilder(ContextSettings(EngineeringLimits(), FileInventory(), RepositoryIndex(EngineeringLimits())))))
        agent.execute(Assignment(Role.ARCHITECT, tmp_path, "task", tmp_path / "result.raw"))
        assert runner.request is not None
        argv = runner.request.argv
        assert argv.count("--extension") == 1
        assert argv[argv.index("--extension") + 1] == str(path)
        assert all(flag in argv for flag in ("--no-extensions", "--no-session", "--no-mcp",
                   "--no-skills", "--no-context-files", "--no-prompt-templates"))
        assert "--no-tools" in argv and "--tools" not in argv
        assert argv[argv.index("--provider") + 1] == "rackai"
        assert argv[argv.index("--model") + 1] == "maxi-brain"
