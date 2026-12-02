from dataclasses import dataclass

from hephaestus.configuration.v2_recovery_policy import V2RecoveryPolicy
from hephaestus.interfaces.engineering.v2_artifact_writer_port import V2ArtifactWriterPort
from hephaestus.interfaces.engineering.v2_compliance_findings_port import V2ComplianceFindingsPort
from hephaestus.interfaces.engineering.v2_implementation_compiler_port import (
    V2ImplementationCompilerPort,
)
from hephaestus.interfaces.engineering.v2_reasoning_port import V2ReasoningPort
from hephaestus.interfaces.repository.inventory_port import InventoryPort


@dataclass(frozen=True)
class V2SourceRefactorServices:
    inventory: InventoryPort
    reasoning: V2ReasoningPort
    compiler: V2ImplementationCompilerPort
    writer: V2ArtifactWriterPort
    findings: V2ComplianceFindingsPort
    recovery: V2RecoveryPolicy
