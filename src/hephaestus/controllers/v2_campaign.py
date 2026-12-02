import json
from dataclasses import asdict, replace

from hephaestus.data_classes.engineering.v2_campaign_context import V2CampaignContext
from hephaestus.data_classes.engineering.v2_campaign_plan_request import V2CampaignPlanRequest
from hephaestus.data_classes.engineering.v2_campaign_request import V2CampaignRequest
from hephaestus.data_classes.engineering.v2_campaign_result import V2CampaignResult
from hephaestus.data_classes.engineering.v2_campaign_services import V2CampaignServices
from hephaestus.data_classes.engineering.v2_specification_request import V2SpecificationRequest
from hephaestus.data_classes.repository.checkpoint import Checkpoint
from hephaestus.enums.v2_leaf_phase import V2LeafPhase
from hephaestus.exceptions.engineering_error import EngineeringError


class V2Campaign:
    def __init__(self, services: V2CampaignServices) -> None:
        self.services = services

    def run(self, request: V2CampaignRequest) -> V2CampaignResult:
        self._validate(request)
        checkpoint = self.services.checkpoints.capture(request.root, request.journal.root / "campaign-baseline")
        if checkpoint.manifest != request.baseline:
            raise EngineeringError("V2 campaign checkpoint differs from pinned baseline")
        try:
            return self._execute(request, checkpoint)
        except Exception as error:
            self._restore(request, checkpoint)
            request.journal.record("v2-campaign-aborted", json.dumps({"reason": str(error)}))
            raise

    def _execute(self, request: V2CampaignRequest, checkpoint: Checkpoint) -> V2CampaignResult:
        baseline_quality = self.services.quality.verify(request, request.baseline)
        if baseline_quality.findings:
            need = self.services.normalization.assess(request, baseline_quality)
            if request.normalization_approval is None:
                self._restore(request, checkpoint)
                diagnostic = ("V2 normalization approval required" if need.baseline_green else
                              "V2 original test baseline is not green; normalization blocked")
                return V2CampaignResult(False, checkpoint.manifest, (), diagnostic, need)
            normalized = self.services.normalization_execution.normalize(request, need)
            request = replace(request, baseline=normalized, normalization_approval=None)
        elif request.normalization_approval is not None:
            raise EngineeringError("V2 normalization approval has no current findings")
        specification = self.services.specificator.specify(V2SpecificationRequest(request.task, request.journal, request.policy.limits))
        plan = self.services.planner.plan(V2CampaignPlanRequest(
            specification, request.policy, request.targets, request.assignments,
            request.all_behaviours_to_single_target))
        request.journal.record("v2-campaign-plan", json.dumps(asdict(plan)))
        initial = V2CampaignContext(request, plan, request.baseline, checkpoint.manifest)
        context = self.services.delivery.deliver(initial)
        if (len(context.packages) != len(plan.packages)
                or any(item.state.phase != V2LeafPhase.VERIFIED for item in context.packages)):
            return self._blocked(context, (checkpoint, "V2 package not verified"))
        verified = tuple(identifier for item in context.packages for identifier in item.verified_behaviours)
        required = tuple(item.behaviour.id for item in specification.behaviours)
        children = tuple(identifier for item in context.packages for identifier in item.subdivision_children)
        if (len(verified) != len(set(verified)) or len(children) != len(set(children))
                or set(required) & set(children) or set(verified) != set(required) | set(children)):
            raise EngineeringError("V2 global behaviour closure is incomplete")
        final_quality = self.services.quality.verify(request, context.current)
        if final_quality.findings:
            return self._blocked(context, (checkpoint, "; ".join(final_quality.findings)))
        context = replace(context, quality_evidence=final_quality.evidence)
        veto = self.services.acceptance.assess(context)
        if veto:
            return self._blocked(context, (checkpoint, veto))
        if self.services.inventory.scan(request.root) != context.current:
            raise EngineeringError("V2 global acceptance candidate changed")
        result = V2CampaignResult(True, context.current, context.packages)
        request.journal.record("v2-accepted-manifest", json.dumps({
            "task_digest": specification.task_digest, "manifest": asdict(context.current),
            "original_baseline": checkpoint.manifest.fingerprint, "delivery_baseline": request.baseline.fingerprint,
            "fingerprint": context.current.fingerprint, "verified_behaviours": verified,
            "closed_root_behaviours": required, "subdivision_children": children,
            "quality_evidence": context.quality_evidence,
            "closed_obligations": tuple(item.id for item in specification.constraints)}))
        return result

    def _blocked(self, context: V2CampaignContext, details: tuple[Checkpoint, str]) -> V2CampaignResult:
        checkpoint, reason = details
        self._restore(context.request, checkpoint)
        context.request.journal.record("v2-campaign-blocked", json.dumps({"reason": reason}))
        return V2CampaignResult(False, checkpoint.manifest, context.packages, reason)

    def _restore(self, request: V2CampaignRequest, checkpoint: Checkpoint) -> None:
        self.services.checkpoints.restore(request.root, checkpoint)
        if self.services.inventory.scan(request.root) != checkpoint.manifest:
            raise EngineeringError("V2 campaign rollback did not restore original baseline")

    def _validate(self, request: V2CampaignRequest) -> None:
        root, journal = request.root, request.journal.root
        if (not root.is_dir() or not journal.is_dir() or any(journal.iterdir())
                or root.resolve().is_relative_to(journal.resolve()) or journal.resolve().is_relative_to(root.resolve())
                or any(path.is_symlink() for path in (root, journal, *root.parents, *journal.parents))
                or (root / ".git").exists() or self.services.inventory.scan(root) != request.baseline):
            raise EngineeringError("V2 campaign requires a pinned disposable candidate and fresh external journal")
        for target in request.targets:
            for name in (*target.source_paths, target.test_path):
                if (root / request.policy.safe_path(name)).exists() != (
                        target.existing is not None and name == target.source_path):
                    raise EngineeringError("V2 campaign target presence differs from commissioned authority")
