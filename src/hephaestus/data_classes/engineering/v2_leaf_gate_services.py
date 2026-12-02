from dataclasses import dataclass

from hephaestus.interfaces.engineering.v2_compliance_findings_port import V2ComplianceFindingsPort
from hephaestus.interfaces.engineering.v2_package_review_port import V2PackageReviewPort
from hephaestus.interfaces.engineering.v2_source_refactor_port import V2SourceRefactorPort
from hephaestus.interfaces.engineering.v2_test_refactor_port import V2TestRefactorPort
from hephaestus.interfaces.validation.repository_compliance_port import RepositoryCompliancePort
from hephaestus.interfaces.verification.v2_test_judgment_port import V2TestJudgmentPort
from hephaestus.interfaces.verification.v2_verification_port import V2VerificationPort


@dataclass(frozen=True)
class V2LeafGateServices:
    package_review: V2PackageReviewPort
    verification: V2VerificationPort
    judgment: V2TestJudgmentPort
    findings: V2ComplianceFindingsPort
    compliance: RepositoryCompliancePort
    refactor: V2SourceRefactorPort
    test_refactor: V2TestRefactorPort
