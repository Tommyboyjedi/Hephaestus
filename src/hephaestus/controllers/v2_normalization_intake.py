import hashlib
import json
from dataclasses import asdict, replace

from hephaestus.data_classes.engineering.v2_campaign_request import V2CampaignRequest
from hephaestus.data_classes.engineering.v2_normalization_need import V2NormalizationNeed
from hephaestus.data_classes.verification.v2_quality_assessment import V2QualityAssessment
from hephaestus.data_classes.verification.v2_verification_request import V2VerificationRequest
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.repository.inventory_port import InventoryPort
from hephaestus.interfaces.verification.v2_verification_port import V2VerificationPort


class V2NormalizationIntake:
    def __init__(self, inventory: InventoryPort, verification: V2VerificationPort) -> None:
        self.inventory = inventory
        self.verification = verification

    def assess(self, request: V2CampaignRequest, quality: V2QualityAssessment) -> V2NormalizationNeed:
        if not quality.findings or self.inventory.scan(request.root) != request.baseline:
            raise EngineeringError("V2 normalization intake requires pinned noncompliant baseline")
        run = self.verification.pytest(V2VerificationRequest(request.root, request.journal, request.policy.red))
        if self.inventory.scan(request.root) != request.baseline:
            raise EngineeringError("V2 normalization intake changed pinned baseline")
        policy_digest = self._digest(json.dumps(asdict(request.policy), sort_keys=True, ensure_ascii=False))
        green = not run.code and not run.defects and bool(run.cases) and all(case.status == "pass" for case in run.cases)
        need = V2NormalizationNeed(request.baseline.fingerprint, policy_digest, quality, run, green, "")
        records = (*quality.evidence, run.evidence)
        evidence = tuple((name, self._digest((request.journal.root / name).read_text(encoding="utf-8")))
                         for name in records)
        fingerprint = self._digest(json.dumps((asdict(need), evidence), sort_keys=True, ensure_ascii=False))
        result = replace(need, approval_fingerprint=fingerprint)
        request.journal.record("v2-normalization-needed", json.dumps(asdict(result), ensure_ascii=False))
        return result

    def _digest(self, content: str) -> str:
        return hashlib.sha256(content.encode("utf-8")).hexdigest()
