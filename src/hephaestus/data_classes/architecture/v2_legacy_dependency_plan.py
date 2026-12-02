from dataclasses import dataclass


@dataclass(frozen=True)
class V2LegacyDependencyPlan:
    protocol_path: str
    protocol_name: str
    consumer_path: str
    consumer_name: str
    parameter: str
