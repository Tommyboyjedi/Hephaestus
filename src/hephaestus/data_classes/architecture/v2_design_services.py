from dataclasses import dataclass

from hephaestus.interfaces.engineering.v2_composition_renderer_port import V2CompositionRendererPort
from hephaestus.interfaces.engineering.v2_existing_source_design_port import (
    V2ExistingSourceDesignPort,
)
from hephaestus.interfaces.engineering.v2_protocol_shape_port import V2ProtocolShapePort


@dataclass(frozen=True)
class V2DesignServices:
    shapes: V2ProtocolShapePort
    composition: V2CompositionRendererPort
    existing: V2ExistingSourceDesignPort
