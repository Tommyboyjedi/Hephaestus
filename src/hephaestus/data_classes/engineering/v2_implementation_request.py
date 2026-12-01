from dataclasses import dataclass

from hephaestus.data_classes.architecture.v2_design_artifacts import V2DesignArtifacts
from hephaestus.data_classes.engineering.v2_method_logic import V2MethodLogic


@dataclass(frozen=True)
class V2ImplementationRequest:
    """Trusted controller-owned design and untrusted method logic, not file replacements."""

    design: V2DesignArtifacts
    methods: tuple[V2MethodLogic, ...]
