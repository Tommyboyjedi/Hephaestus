from dataclasses import dataclass

from hephaestus.configuration.v2_recovery_policy import V2RecoveryPolicy
from hephaestus.interfaces.engineering.v2_artifact_writer_port import V2ArtifactWriterPort
from hephaestus.interfaces.engineering.v2_compliance_findings_port import V2ComplianceFindingsPort
from hephaestus.interfaces.engineering.v2_reasoning_port import V2ReasoningPort
from hephaestus.interfaces.engineering.v2_test_repair_compiler_port import V2TestRepairCompilerPort
from hephaestus.interfaces.repository.inventory_port import InventoryPort
from hephaestus.interfaces.validation.syntax_port import SyntaxPort


@dataclass(frozen=True)
class V2TestRefactorServices:
    inventory: InventoryPort
    reasoning: V2ReasoningPort
    compiler: V2TestRepairCompilerPort
    writer: V2ArtifactWriterPort
    syntax: SyntaxPort
    recovery: V2RecoveryPolicy
    findings: V2ComplianceFindingsPort
