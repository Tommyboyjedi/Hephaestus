from dataclasses import dataclass

from hephaestus.data_classes.engineering.v2_leaf_result import V2LeafResult
from hephaestus.data_classes.repository.manifest import Manifest


@dataclass(frozen=True)
class V2CampaignResult:
    accepted: bool
    manifest: Manifest
    packages: tuple[V2LeafResult, ...]
    diagnostic: str = ""
