from dataclasses import dataclass

from hephaestus.interfaces.engineering.v2_artifact_writer_port import V2ArtifactWriterPort
from hephaestus.interfaces.validation.repository_compliance_port import RepositoryCompliancePort
from hephaestus.interfaces.validation.syntax_port import SyntaxPort
from hephaestus.interfaces.verification.v2_static_checks_port import V2StaticChecksPort


@dataclass(frozen=True)
class V2ComplianceFindingServices:
    writer: V2ArtifactWriterPort
    syntax: SyntaxPort
    compliance: RepositoryCompliancePort
    static: V2StaticChecksPort
