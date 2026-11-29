from typing import Protocol

from hephaestus.configuration.pi_config import PiConfig
from hephaestus.interfaces.engineering.workflow_port import WorkflowPort


class WorkflowFactoryPort(Protocol):
    def compose(self, config: PiConfig, verification: tuple[tuple[str, ...], int]) -> WorkflowPort: ...
