from dataclasses import dataclass

from hephaestus.data_classes.architecture.v2_existing_source_authority import (
    V2ExistingSourceAuthority,
)
from hephaestus.data_classes.architecture.v2_legacy_dependency_plan import V2LegacyDependencyPlan


@dataclass(frozen=True)
class V2NormalizationTarget:
    path: str
    authority: V2ExistingSourceAuthority
    finding: str
    existing_binding: str | None = None
    migration: V2LegacyDependencyPlan | None = None
    additional_findings: tuple[str, ...] = ()

    @property
    def write_path(self) -> str:
        return "architecture.json" if self.existing_binding is not None or self.migration is not None else self.path

    @property
    def write_paths(self) -> tuple[str, ...]:
        if self.migration is not None:
            return (self.migration.protocol_path, self.migration.consumer_path, self.write_path)
        return (self.write_path,)

    @property
    def findings(self) -> tuple[str, ...]:
        return (self.finding, *self.additional_findings)
