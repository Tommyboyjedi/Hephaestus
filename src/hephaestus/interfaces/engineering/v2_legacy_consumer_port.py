from typing import Protocol

from hephaestus.data_classes.architecture.v2_legacy_consumer_artifact import (
    V2LegacyConsumerArtifact,
)
from hephaestus.data_classes.architecture.v2_legacy_consumer_request import V2LegacyConsumerRequest


class V2LegacyConsumerPort(Protocol):
    def compile(self, request: V2LegacyConsumerRequest) -> V2LegacyConsumerArtifact: ...
