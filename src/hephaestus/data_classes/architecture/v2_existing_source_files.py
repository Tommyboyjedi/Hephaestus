from dataclasses import dataclass

from hephaestus.data_classes.architecture.registry import Registry


@dataclass(frozen=True)
class V2ExistingSourceFiles:
    registry: Registry
    registry_text: str
    source: str
