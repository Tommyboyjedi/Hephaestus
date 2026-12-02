from dataclasses import dataclass

from hephaestus.interfaces.engineering.v2_pi_prompt_port import V2PiPromptPort
from hephaestus.interfaces.validation.provider_extension_port import ProviderExtensionPort
from hephaestus.interfaces.verification.process_runner import ProcessRunner


@dataclass(frozen=True)
class V2PiServices:
    runner: ProcessRunner
    extension: ProviderExtensionPort
    prompts: V2PiPromptPort
