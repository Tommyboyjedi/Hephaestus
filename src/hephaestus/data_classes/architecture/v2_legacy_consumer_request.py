from dataclasses import dataclass

from hephaestus.data_classes.architecture.v2_legacy_dependency_plan import V2LegacyDependencyPlan


@dataclass(frozen=True)
class V2LegacyConsumerRequest:
    plan: V2LegacyDependencyPlan
    source: str
    implementation_name: str
    implementation_module: str
    protocol_module: str
