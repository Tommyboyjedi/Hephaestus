from typing import Protocol

from hephaestus.configuration.pi_config import PiConfig


class ProviderExtensionPort(Protocol):
    def arguments(self, config: PiConfig) -> tuple[str, ...]: ...
