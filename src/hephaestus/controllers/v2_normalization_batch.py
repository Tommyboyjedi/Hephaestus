import json
from collections import Counter
from dataclasses import asdict, replace

from hephaestus.data_classes.engineering.v2_campaign_request import V2CampaignRequest
from hephaestus.data_classes.engineering.v2_normalization_batch_services import (
    V2NormalizationBatchServices,
)
from hephaestus.data_classes.engineering.v2_normalization_need import V2NormalizationNeed
from hephaestus.data_classes.repository.manifest import Manifest
from hephaestus.data_classes.verification.v2_verification_request import V2VerificationRequest
from hephaestus.exceptions.engineering_error import EngineeringError


class V2NormalizationBatch:
    def __init__(self, services: V2NormalizationBatchServices) -> None:
        self.services = services

    def repair(self, request: V2CampaignRequest, fresh: V2NormalizationNeed) -> Manifest:
        approval = request.normalization_approval
        if approval is None:
            raise EngineeringError("V2 normalization batch requires approval")
        expected = Counter(fresh.assessment.findings)
        if Counter(self.services.compliance.inspect(request.root)) != expected:
            raise EngineeringError("V2 normalization staged findings differ from approved evidence")
        current = request.baseline
        for target in approval.targets:
            step = replace(request, baseline=current, normalization_approval=replace(
                approval, target=target, additional_targets=()))
            revised = self._repair(step)
            expected[target.finding] -= 1
            findings = self.services.compliance.inspect(request.root)
            if Counter(findings) != +expected:
                raise EngineeringError("V2 normalization repair did not remove exactly its assigned finding")
            run = self.services.verification.pytest(V2VerificationRequest(
                request.root, request.journal, request.policy.red))
            if run.code or run.defects or run.cases != fresh.original_tests.cases:
                raise EngineeringError("V2 normalization changed original test outcomes")
            if self.services.inventory.scan(request.root) != revised:
                raise EngineeringError("V2 normalization staged candidate changed during verification")
            request.journal.record("v2-normalization-step", json.dumps({
                "target": asdict(target), "written_path": target.write_path,
                "before": current.fingerprint, "after": revised.fingerprint,
                "remaining_findings": findings, "test_evidence": run.evidence}))
            current = revised
        return current

    def _repair(self, request: V2CampaignRequest) -> Manifest:
        approval = request.normalization_approval
        assert approval is not None
        target = approval.target
        path = request.root / request.policy.safe_path(target.path)
        if (request.policy.is_protected(target.path) or not request.policy.matches(target.path, request.policy.source)
                or not request.baseline.contains(target.path) or not path.is_file()
                or self.services.inventory.scan(request.root) != request.baseline):
            raise EngineeringError("V2 normalization exceeded approved source authority")
        change = (self.services.adoption.compile(request) if target.existing_binding is not None
                  else self.services.repair.repair(request))
        path = request.root / request.policy.safe_path(target.write_path)
        if (change.path != target.write_path or change.content is None or not change.content
                or len(change.content.encode()) > request.policy.limits.file_bytes
                or not request.baseline.contains(target.write_path) or not path.is_file()
                or self.services.inventory.scan(request.root) != request.baseline):
            raise EngineeringError("V2 normalization exceeded approved source authority")
        content = change.content.encode()
        if path.read_bytes() == content:
            raise EngineeringError("V2 normalization repair did not change source")
        path.write_bytes(content)
        revised = self.services.inventory.scan(request.root)
        retained = Manifest(tuple(item for item in request.baseline.entries if item.path != change.path))
        if not revised.includes(retained) or len(revised.entries) != len(request.baseline.entries):
            raise EngineeringError("V2 normalization modified unapproved files")
        return revised
