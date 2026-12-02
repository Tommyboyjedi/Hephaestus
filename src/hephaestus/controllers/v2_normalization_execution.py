import hashlib
import json
import re
import shutil
from collections import Counter
from dataclasses import asdict, replace
from pathlib import Path
from tempfile import TemporaryDirectory

from hephaestus.data_classes.engineering.v2_campaign_request import V2CampaignRequest
from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.data_classes.engineering.v2_final_decision import V2FinalDecision
from hephaestus.data_classes.engineering.v2_normalization_execution_services import (
    V2NormalizationExecutionServices,
)
from hephaestus.data_classes.engineering.v2_normalization_need import V2NormalizationNeed
from hephaestus.data_classes.repository.manifest import Manifest
from hephaestus.data_classes.verification.v2_verification_request import V2VerificationRequest
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from hephaestus.exceptions.engineering_error import EngineeringError


class V2NormalizationExecution:
    def __init__(self, services: V2NormalizationExecutionServices) -> None:
        self.services = services

    def normalize(self, request: V2CampaignRequest, fresh: V2NormalizationNeed) -> Manifest:
        self._validate(request, fresh)
        approval = request.normalization_approval
        assert approval is not None
        request.journal.record("v2-normalization-approval", json.dumps({
            "fingerprint": approval.fingerprint, "targets": [asdict(target) for target in approval.targets],
            "candidate": fresh.candidate, "policy_digest": fresh.policy_digest}))
        with TemporaryDirectory(prefix="v2-normalize-", dir=request.journal.root) as directory:
            root = Path(directory) / "candidate"
            shutil.copytree(request.root, root)
            if self.services.inventory.scan(root) != request.baseline:
                raise EngineeringError("V2 normalization staging differs from pinned baseline")
            revised = self.services.batch.repair(replace(request, root=root), fresh)
            staged = replace(request, root=root, baseline=revised, normalization_approval=None)
            run = self.services.verification.pytest(V2VerificationRequest(root, request.journal, request.policy.red))
            if run.code or run.defects or run.cases != fresh.original_tests.cases:
                raise EngineeringError("V2 normalization changed original test outcomes")
            quality = self.services.quality.verify(staged, revised)
            if quality.findings:
                raise EngineeringError("V2 normalization remains noncompliant: " + "; ".join(quality.findings))
            original_tests = tuple((item.path, (request.root / item.path).read_text(encoding="utf-8"))
                                   for item in request.baseline.entries
                                   if item.path.startswith("tests/") and item.path.endswith(".py"))
            quality_logs = tuple((name, (request.journal.root / name).read_text(encoding="utf-8"))
                                 for name in quality.evidence)
            paths = tuple(dict.fromkeys(path for target in approval.targets
                                        for path in (target.path, *target.write_paths)))
            original = tuple((path, (request.root / path).read_text(encoding="utf-8")
                              if request.baseline.contains(path) else None) for path in paths)
            normalized = tuple((path, (root / path).read_text(encoding="utf-8")) for path in paths)
            facts = (("purpose", "Independently assess exact behavior and contract preservation; no feature work"),
                     ("original_source", json.dumps(original)), ("normalized_source", json.dumps(normalized)),
                     ("selected_finding", json.dumps(fresh.assessment.findings)),
                     ("original_tests", json.dumps(asdict(fresh.original_tests))),
                     ("normalized_tests", json.dumps(asdict(run))), ("quality_evidence", json.dumps(quality_logs)),
                     ("original_test_sources", json.dumps(original_tests)))
            decision = self.services.reasoning.decide(V2Commission(V2ReasoningKind.NORMALIZATION_REVIEW, None, facts))
            if not isinstance(decision, V2FinalDecision):
                raise EngineeringError("V2 normalization Reviewer returned foreign decision")
            request.journal.record("v2-normalization-review", json.dumps(asdict(decision)))
            if not (decision.correct_behaviour and decision.preserves_contracts and decision.tests_adequate):
                raise EngineeringError("V2 normalization review veto: " + decision.reason)
            if self.services.inventory.scan(root) != revised or self.services.inventory.scan(request.root) != request.baseline:
                raise EngineeringError("V2 normalization candidate changed during review")
            checkpoint = self.services.checkpoints.capture(root, request.journal.root / "normalized-baseline")
            if checkpoint.manifest != revised:
                raise EngineeringError("V2 normalized checkpoint differs from reviewed candidate")
            self.services.checkpoints.restore(request.root, checkpoint)
        if self.services.inventory.scan(request.root) != revised:
            raise EngineeringError("V2 normalized baseline restore differs from approved manifest")
        request.journal.record("v2-normalized-baseline", json.dumps({
            "original": request.baseline.fingerprint, "manifest": asdict(revised),
            "approval": approval.fingerprint, "quality_evidence": quality.evidence}))
        return revised

    def _validate(self, request: V2CampaignRequest, fresh: V2NormalizationNeed) -> None:
        approval = request.normalization_approval
        if approval is None:
            raise EngineeringError("V2 normalization requires explicit approval")
        old, root = approval.need, approval.evidence_root
        if (not old.baseline_green or not fresh.baseline_green or old.candidate != fresh.candidate
                or old.policy_digest != fresh.policy_digest or old.original_tests.cases != fresh.original_tests.cases
                or old.assessment.findings != fresh.assessment.findings
                or Counter(fresh.assessment.findings) != Counter(finding for target in approval.targets for finding in target.findings)
                or sum(len(target.write_paths) for target in approval.targets) > request.policy.limits.proposal_files
                or any(target.additional_findings and target.migration is None for target in approval.targets)
                or any(target.existing_binding is not None and target.migration is not None for target in approval.targets)
                or len({(target.path, target.authority.methods) for target in approval.targets}) != len(approval.targets)
                or any(len(target.authority.methods) != 1 for target in approval.targets
                       if target.existing_binding is None and target.migration is None)
                or root.resolve() == request.journal.root.resolve() or not root.is_dir()
                or root.resolve().is_relative_to(request.root.resolve())
                or request.root.resolve().is_relative_to(root.resolve())
                or any(item.is_symlink() for item in (root, *root.parents))):
            raise EngineeringError("V2 normalization approval is stale or outside supported scope")
        records = (*old.assessment.evidence, old.original_tests.evidence)
        if any(not re.fullmatch(r"[0-9]+-v2-(integrated-architecture|integrated-quality|pytest)\.json", name)
               or not (root / name).is_file() or (root / name).is_symlink() for name in records):
            raise EngineeringError("V2 normalization approval evidence is unavailable")
        evidence = tuple((name, hashlib.sha256((root / name).read_bytes()).hexdigest()) for name in records)
        payload = json.dumps((asdict(replace(old, approval_fingerprint="")), evidence),
                             sort_keys=True, ensure_ascii=False)
        if hashlib.sha256(payload.encode()).hexdigest() != approval.fingerprint or old.approval_fingerprint != approval.fingerprint:
            raise EngineeringError("V2 normalization approval fingerprint mismatch")
