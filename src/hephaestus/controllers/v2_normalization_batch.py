import hashlib
import json
from collections import Counter
from dataclasses import asdict, replace

from hephaestus.data_classes.engineering.v2_campaign_request import V2CampaignRequest
from hephaestus.data_classes.engineering.v2_normalization_batch_services import (
    V2NormalizationBatchServices,
)
from hephaestus.data_classes.engineering.v2_normalization_need import V2NormalizationNeed
from hephaestus.data_classes.reports.file_change import FileChange
from hephaestus.data_classes.repository.file_digest import FileDigest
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
            expected.subtract(target.findings)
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
                "target": asdict(target), "written_path": target.write_path, "written_paths": target.write_paths,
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
        if target.migration is not None:
            changes = self.services.migration.compile(request)
        elif target.existing_binding is not None:
            changes = (self.services.adoption.compile(request),)
        else:
            changes = (self.services.repair.repair(request),)
        if (tuple(change.path for change in changes) != target.write_paths
                or len(set(target.write_paths)) != len(target.write_paths)
                or self.services.inventory.scan(request.root) != request.baseline):
            raise EngineeringError("V2 normalization exceeded approved source authority")
        current = request.baseline
        for change in changes:
            current = self._apply(replace(request, baseline=current), change)
        return current

    def _apply(self, request: V2CampaignRequest, change: FileChange) -> Manifest:
        approval = request.normalization_approval
        assert approval is not None
        target, policy = approval.target, request.policy
        name = change.path
        path = request.root / policy.safe_path(name)
        new = target.migration is not None and name == target.migration.protocol_path
        if (change.content is None or not change.content or len(change.content.encode()) > policy.limits.file_bytes
                or request.baseline.contains(name) == new or path.exists() == new
                or path.is_symlink() or any(parent.is_symlink() for parent in path.parents)
                or not path.parent.is_dir()):
            raise EngineeringError("V2 normalization exceeded approved source authority")
        if name == "architecture.json":
            if policy.matches(name, policy.immutable) or name in policy.authority:
                raise EngineeringError("V2 normalization registry is protected")
        elif policy.is_protected(name) or not policy.matches(name, policy.source):
            raise EngineeringError("V2 normalization source is protected")
        content = change.content.encode()
        if not new and path.read_bytes() == content:
            raise EngineeringError("V2 normalization repair did not change source")
        with path.open("xb" if new else "wb") as stream:
            stream.write(content)
        digest = FileDigest(name, hashlib.sha256(content).hexdigest())
        retained = tuple(item for item in request.baseline.entries if item.path != name)
        expected = Manifest(tuple(sorted((*retained, digest), key=lambda item: item.path)))
        if self.services.inventory.scan(request.root) != expected:
            raise EngineeringError("V2 normalization modified unapproved files")
        return expected
