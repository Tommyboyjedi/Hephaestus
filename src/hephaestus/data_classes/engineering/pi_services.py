from dataclasses import dataclass

from hephaestus.interfaces.engineering.prompt_port import PromptPort
from hephaestus.interfaces.repository.repository_context_port import RepositoryContextPort
from hephaestus.interfaces.validation.provider_extension_port import ProviderExtensionPort
from hephaestus.interfaces.verification.process_runner import ProcessRunner
from hephaestus.interfaces.verification.report_codec_port import ReportCodecPort


@dataclass(frozen=True)
class PiServices:
    runner: ProcessRunner
    codec: ReportCodecPort
    prompts: PromptPort
    extension: ProviderExtensionPort
    context: RepositoryContextPort
