from dataclasses import dataclass

from hephaestus.interfaces.engineering.v2_legacy_consumer_port import V2LegacyConsumerPort
from hephaestus.interfaces.engineering.v2_protocol_shape_port import V2ProtocolShapePort
from hephaestus.interfaces.validation.registry_port import RegistryPort


@dataclass(frozen=True)
class V2LegacyMigrationServices:
    registry: RegistryPort
    shapes: V2ProtocolShapePort
    consumer: V2LegacyConsumerPort
