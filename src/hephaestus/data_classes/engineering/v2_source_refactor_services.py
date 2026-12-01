from dataclasses import dataclass

from hephaestus.configuration.v2_recovery_policy import V2RecoveryPolicy
from hephaestus.interfaces.engineering.v2_artifact_writer_port import V2ArtifactWriterPort
from hephaestus.interfaces.engineering.v2_implementation_compiler_port import (
    V2ImplementationCompilerPort,
)
from hephaestus.interfaces.engineering.v2_reasoning_port import V2ReasoningPort
from hephaestus.interfaces.repository.inventory_port import InventoryPort
from hephaestus.interfaces.validation.repository_compliance_port import RepositoryCompliancePort


@dataclass(frozen=True)
class V2SourceRefactorServices:
    inventory: InventoryPort
    reasoning: V2ReasoningPort
    compiler: V2ImplementationCompilerPort
    writer: V2ArtifactWriterPort
    compliance: RepositoryCompliancePort
    recovery: V2RecoveryPolicy
