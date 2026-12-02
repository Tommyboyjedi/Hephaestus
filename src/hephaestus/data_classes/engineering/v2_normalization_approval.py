from dataclasses import dataclass
from pathlib import Path

from hephaestus.data_classes.engineering.v2_normalization_need import V2NormalizationNeed
from hephaestus.data_classes.engineering.v2_normalization_target import V2NormalizationTarget


@dataclass(frozen=True)
class V2NormalizationApproval:
    need: V2NormalizationNeed
    evidence_root: Path
    fingerprint: str
    target: V2NormalizationTarget
    additional_targets: tuple[V2NormalizationTarget, ...] = ()

    @property
    def targets(self) -> tuple[V2NormalizationTarget, ...]:
        return (self.target, *self.additional_targets)
