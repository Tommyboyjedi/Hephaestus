import json
from dataclasses import asdict

from hephaestus.data_classes.engineering.v2_campaign_request import V2CampaignRequest
from hephaestus.data_classes.repository.manifest import Manifest
from hephaestus.data_classes.verification.v2_quality_assessment import V2QualityAssessment
from hephaestus.data_classes.verification.v2_quality_services import V2QualityServices
from hephaestus.data_classes.verification.v2_verification_view_request import (
    V2VerificationViewRequest,
)
from hephaestus.exceptions.engineering_error import EngineeringError


class V2Quality:
    def __init__(self, services: V2QualityServices) -> None:
        self.services = services

    def verify(self, request: V2CampaignRequest, expected: Manifest) -> V2QualityAssessment:
        if self.services.inventory.scan(request.root) != expected:
            raise EngineeringError("V2 quality candidate is stale")
        issues = self.services.compliance.inspect(request.root)
        if self.services.inventory.scan(request.root) != expected:
            raise EngineeringError("V2 architecture audit changed canonical candidate")
        if issues:
            record = request.journal.record("v2-integrated-architecture", json.dumps({
                "candidate": expected.fingerprint, "findings": issues}))
            return V2QualityAssessment(issues, (record.name,))
        commands = tuple(dict.fromkeys((*request.policy.verify, *self.services.quality.commands(request.root))))
        records = []
        findings = []
        for command in commands:
            if self.services.inventory.scan(request.root) != expected:
                raise EngineeringError("V2 quality candidate is stale")
            with self.services.views.open(V2VerificationViewRequest(
                    request.root, request.journal.root, expected, "quality")) as target:
                result = self.services.verifier.execute(command, target)
                record = request.journal.record("v2-integrated-quality", json.dumps({
                    "command": command, "candidate": expected.fingerprint, "result": asdict(result)}))
                records.append(record.name)
                if not self.services.inventory.scan(target).includes(expected):
                    raise EngineeringError("V2 integrated quality modified pinned input")
                if result.code:
                    findings.append("Mandatory quality failed: " + " ".join(command))
            if self.services.inventory.scan(request.root) != expected:
                raise EngineeringError("V2 quality changed canonical candidate")
        return V2QualityAssessment(tuple(findings), tuple(records))
