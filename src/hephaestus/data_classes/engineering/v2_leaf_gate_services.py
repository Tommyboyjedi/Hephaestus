from dataclasses import dataclass

from hephaestus.interfaces.engineering.v2_reasoning_port import V2ReasoningPort
from hephaestus.interfaces.validation.repository_compliance_port import RepositoryCompliancePort
from hephaestus.interfaces.validation.syntax_port import SyntaxPort
from hephaestus.interfaces.verification.v2_test_judgment_port import V2TestJudgmentPort
from hephaestus.interfaces.verification.v2_verification_port import V2VerificationPort


@dataclass(frozen=True)
class V2LeafGateServices:
    reasoning: V2ReasoningPort
    verification: V2VerificationPort
    judgment: V2TestJudgmentPort
    syntax: SyntaxPort
    compliance: RepositoryCompliancePort
