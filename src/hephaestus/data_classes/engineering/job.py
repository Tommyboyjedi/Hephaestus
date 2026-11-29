from dataclasses import dataclass
from pathlib import Path

from hephaestus.configuration.policy import Policy


@dataclass(frozen=True)
class Job:
    repository: Path
    revision: str
    task: str
    output: Path
    policy: Policy
    normalization_approved: bool = False
