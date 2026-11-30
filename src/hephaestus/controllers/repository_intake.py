import json
from dataclasses import replace

from hephaestus.data_classes.engineering.intake_services import IntakeServices
from hephaestus.data_classes.engineering.normalization_request import NormalizationRequest
from hephaestus.data_classes.engineering.verification_request import VerificationRequest
from hephaestus.data_classes.reports.evidence_context import EvidenceContext
from hephaestus.interfaces.engineering.team_port import TeamPort


class RepositoryIntake:
    def __init__(self, team: TeamPort, services: IntakeServices) -> None:
        self.team = team
        self.services = services

    def inspect(self, request: NormalizationRequest) -> EvidenceContext:
        root, journal = request.prepared.candidate, request.journal
        issues = self.services.compliance.inspect(root)
        count = len(request.job.policy.verify) + 1
        if not issues:
            commands = self.services.quality.commands(root)
            codes = tuple(self.team.verify(VerificationRequest(root, journal, command))
                          for command in commands)
            count += len(codes)
            issues = tuple("Mandatory verification failed: " + " ".join(command)
                           for command, code in zip(commands, codes, strict=True) if code)
        journal.record("intake-compliance", json.dumps(issues))
        return replace(request.context,
                       task="Assess the existing repository against approved standards. No feature work.",
                       source_scope=("*.py",), test_scope=("*.py",), compliance_findings=issues,
                       verification_logs=journal.verification_logs(count),
                       mechanical_intake_passed=not issues)

