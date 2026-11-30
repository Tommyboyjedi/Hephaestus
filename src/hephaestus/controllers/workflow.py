import json
import logging
from dataclasses import asdict, replace

from hephaestus.data_classes.engineering.delivery_request import DeliveryRequest
from hephaestus.data_classes.engineering.job import Job
from hephaestus.data_classes.engineering.normalization_request import NormalizationRequest
from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.engineering.verification_request import VerificationRequest
from hephaestus.data_classes.engineering.workflow_services import WorkflowServices
from hephaestus.data_classes.reports.behaviour_specification import BehaviourSpecification
from hephaestus.data_classes.reports.blocker import Blocker
from hephaestus.data_classes.reports.evidence_context import EvidenceContext
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.team_port import TeamPort
from hephaestus.interfaces.repository.journal_port import JournalPort
from hephaestus.interfaces.repository.workspace_port import WorkspacePort


class Workflow:
    def __init__(self, team: TeamPort, services: WorkflowServices) -> None:
        self.team = team
        self.services = services
        self.logger = logging.getLogger(__name__)

    def run(self, job: Job) -> str:
        if job.output.resolve().is_relative_to(job.repository.resolve()):
            raise EngineeringError("Output must be outside the target repository")
        job.output.mkdir(mode=0o700, parents=True, exist_ok=False)
        journal: JournalPort = self.services.journal(job.output)
        try:
            result = self._run(job, journal)
        except Exception as error:
            self.logger.exception("Engineering workflow failed")
            result = "blocked"
            journal.record("failure", json.dumps({"type": type(error).__name__, "message": str(error)}))
            if not journal.has_escalation():
                journal.record_escalation(Blocker("controller", str(error)))
        serialized = json.dumps({"status": result})
        journal.record("final", serialized)
        (job.output / "status.json").write_text(serialized)
        return result

    def _run(self, job: Job, journal: JournalPort) -> str:
        prepared = self.services.repository.prepare(job)
        baseline, root, sha = prepared.baseline, prepared.candidate, prepared.revision
        workspace: WorkspacePort = self.services.workspace(root, job.policy)
        context = EvidenceContext(job.task, sha, job.policy.source, job.policy.tests,
                                  job.policy.immutable, job.policy.exceptions,
                                  self.services.repository.authority(baseline, job.policy.authority))
        for command in (*job.policy.verify, job.policy.red):
            if self.team.verify(VerificationRequest(baseline, journal, command)) != 0:
                raise EngineeringError("Baseline verification failed")
        normalized = self.services.normalization.run(NormalizationRequest(job, prepared, journal, workspace, context))
        if normalized is None:
            approval = json.dumps({
                "revision": sha, "reason": "Repository normalization is required before feature work",
                "action": "Resubmit the same job at this revision with --approve-normalization and a new output directory",
                "evidence": [path.name for path in sorted(job.output.glob("*-intake-compliance.json"))]
                + [path.name for path in sorted(job.output.glob("*-reviewer-output.json"))],
            })
            journal.record("approval-required", approval)
            (job.output / "approval-required.json").write_text(approval)
            return "approval_required"
        baseline = normalized
        workspace = self.services.workspace(root, job.policy)
        context = replace(context, request_index=self.services.traceability.index(context.task))
        journal.record("request-index", json.dumps({
            "task": context.task, "spans": [asdict(span) for span in context.request_index]}))
        specification = self.team.role(RoleRequest(Role.SPECIFICATOR, root, journal,
            replace(context, phase="specification"), job.policy, workspace))
        if not isinstance(specification, BehaviourSpecification):
            raise EngineeringError("Specificator did not produce behavioural specification")
        journal.record("behaviour-specification", json.dumps(asdict(specification)))
        tree = self.services.hierarchy.roots(specification, job.policy.limits)
        journal.record("behaviour-tree", json.dumps(asdict(tree)))
        context = replace(context, specification=specification, behaviour_tree=tree)
        return self.services.campaign.run(DeliveryRequest(
            job, journal, workspace, baseline, root, (), workspace.freeze_tests(), (), context))
