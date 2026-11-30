from dataclasses import dataclass
from pathlib import Path

from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.reports.architect_plan import ArchitectPlan


@dataclass(frozen=True)
class RegistryUpdateRequest:
    baseline: Path
    plan: ArchitectPlan
    policy: Policy
    preserve_existing: bool = False
