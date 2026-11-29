import json
import logging
import shutil
from dataclasses import asdict, replace
from pathlib import Path

from .configuration import EngineeringLimits
from .context import Blocker, Consultation, EvidenceContext, Feedback
from .domain import Agent, Assignment, EngineeringError, Role
from .ports import (
    DeliveryRequest,
    DeliveryServices,
    Job,
    JournalPort,
    RoleRequest,
    StandardsRequest,
    TeamPort,
    TeamServices,
    VerificationRequest,
    WorkflowServices,
    WorkspacePort,
)
from .reports import ArchitectPlan, FileProposal, Review, RoleResponse, TestAssessment


class Journal:
    def __init__(self, root: Path, limits: EngineeringLimits) -> None:
        self.root = root
        self.limits = limits
        self.index = 0

    def record(self, name: str, serialized: str) -> Path:
        self.index += 1
        path = self.root / f"{self.index:03d}-{name}.json"
        path.write_text(serialized, encoding="utf-8")
        return path

    def verification_logs(self, count: int) -> tuple[str, ...]:
        paths = sorted(self.root.glob("*-verification.json"))[-count:]
        logs = tuple(path.read_text() for path in paths)
        if len(paths) != count or sum(len(log) for log in logs) > self.limits.review_chars:
            raise EngineeringError("Verification evidence missing or exceeds review budget")
        return logs

    def record_escalation(self, details: Blocker) -> None:
        serialized = json.dumps({**asdict(details), "target": "operator",
                                 "action": "resolve and commission a new run"}, indent=2)
        self.record("escalation", serialized)
        (self.root / "escalation.json").write_text(serialized)

    def has_escalation(self) -> bool:
        return (self.root / "escalation.json").exists()


class EngineeringTeam:
    def __init__(self, agent: Agent, services: TeamServices) -> None:
        self.agent = agent
        self.services = services

    def role(self, request: RoleRequest) -> RoleResponse:
        role, journal, evidence = request.role, request.journal, request.evidence
        handover = evidence
        for attempt in range(self.services.limits.consultations + 1):
            response = self._invoke(replace(request, evidence=handover))
            route = self.services.authority.escalation(role, response)
            if route is None:
                self.services.reports.validate_report((role, evidence.phase), response)
                return response
            journal.record("handover", json.dumps({
                "source": role.value, "target": route.target, "reason": route.reason}))
            if route.target == "operator":
                journal.record_escalation(Blocker(role.value, route.reason))
                raise EngineeringError(route.reason)
            if attempt == self.services.limits.consultations:
                raise EngineeringError("Consultation budget exhausted")
            advice = self._invoke(replace(request, role=Role(route.target), evidence=replace(
                evidence, phase="consultation", requester=role.value, question=route.reason)))
            clarification = self.services.reports.validate_advice(advice)
            if clarification.requires_operator:
                journal.record_escalation(Blocker(route.target, clarification.advice))
                raise EngineeringError(clarification.advice)
            handover = replace(handover, consultations=(*handover.consultations,
                Consultation(route.target, route.reason, clarification.advice)))
        raise AssertionError("Unreachable consultation state")

    def _invoke(self, request: RoleRequest) -> RoleResponse:
        role, root, journal, evidence = (
            request.role, request.root, request.journal, request.evidence)
        before = self.services.inventory.scan(root)
        view = journal.root / "agent-view"
        if view.exists():
            shutil.rmtree(view)
        shutil.copytree(root, view)
        path = journal.record(role.value + "-input", json.dumps(asdict(evidence))).with_suffix(".raw")
        instruction = self.services.prompts.render(role, evidence)
        path.with_suffix(".prompt").write_text(instruction, encoding="utf-8")
        try:
            response = self.agent.execute(Assignment(role, view, instruction, path, evidence.phase))
            journal.record(role.value + "-output", self.services.codec.encode(response))
        finally:
            shutil.rmtree(view)
        if self.services.inventory.scan(root) != before:
            raise EngineeringError("Agent modified canonical candidate")
        return response

    def verify(self, request: VerificationRequest) -> int:
        root, journal = request.root, request.journal
        before = self.services.inventory.scan(root)
        target = journal.root / "verification-view"
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(root, target)
        try:
            result = self.services.verifier.execute(request.command, target)
            journal.record("verification", json.dumps({
                "command": request.command, "code": result.code, "output": result.output}))
            if not self.services.inventory.scan(target).includes(before):
                raise EngineeringError("Verifier modified tracked inputs in its execution view")
        finally:
            shutil.rmtree(target)
        if self.services.inventory.scan(root) != before:
            raise EngineeringError("Verifier modified canonical candidate")
        return result.code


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
        plan = self.team.role(RoleRequest(Role.ARCHITECT, root, journal,
                                         replace(context, phase="design")))
        if not isinstance(plan, ArchitectPlan):
            raise EngineeringError("Architect did not produce design")
        scope = self.services.authority.approved_scope(plan, job.policy)
        context = replace(context, architecture=plan, approved_source_paths=scope)
        tests = self.team.role(RoleRequest(Role.TESTER, root, journal,
                                          replace(context, phase="test_design")))
        if not isinstance(tests, FileProposal):
            raise EngineeringError("Tester did not propose tests")
        added = workspace.apply(Role.TESTER, tests)
        self.services.standards.check_tests(StandardsRequest(baseline, root, added, (), ()))
        frozen = workspace.freeze_tests()
        if self.team.verify(VerificationRequest(root, journal, job.policy.red)) not in job.policy.red_codes:
            raise EngineeringError("New tests did not produce expected red result")
        context = replace(context, test_rationale=tests.description,
                          red_evidence=journal.verification_logs(1))
        preflight = self.team.role(RoleRequest(Role.REVIEWER, root, journal, replace(
            context, phase="preflight", candidate_diff=self.services.repository.diff(baseline, root))))
        if not isinstance(preflight, Review) or not self.services.reports.review_approved(preflight):
            journal.record_escalation(Blocker("reviewer", "Preflight rejected",
                                              preflight if isinstance(preflight, Review) else None))
            raise EngineeringError("Preflight rejected")
        context = replace(context, preflight=preflight, feedback=Feedback(
            "New tests frozen; baseline green, new tests red; preflight approved."))
        return self.services.delivery.run(DeliveryRequest(
            job, journal, workspace, baseline, root, plan.contracts, frozen, scope, context))


class Delivery:
    def __init__(self, team: TeamPort, services: DeliveryServices) -> None:
        self.team = team
        self.services = services

    def run(self, request: DeliveryRequest) -> str:
        job, journal, workspace = request.job, request.journal, request.workspace
        baseline, root = request.baseline, request.root
        context = request.context
        for attempt in range(job.policy.max_attempts):
            context = replace(context, attempt=attempt + 1)
            response = self.team.role(RoleRequest(Role.DEVELOPER, root, journal,
                                                 replace(context, phase="implementation")))
            try:
                self.services.authority.validate_source_proposal(response, request.scope)
                if not isinstance(response, FileProposal):
                    raise EngineeringError("Developer did not propose source")
                workspace.apply(Role.DEVELOPER, response)
                changed = tuple(item.path for item in workspace.current_manifest().entries
                                if workspace.baseline.get(item.path) != item.digest
                                and not request.frozen.contains(item.path))
                self.services.standards.check(StandardsRequest(
                    baseline, root, changed, request.contracts, job.policy.exceptions))
            except (EngineeringError, SyntaxError) as error:
                context = replace(context, feedback=Feedback(str(error)))
                journal.record("rejected", json.dumps(str(error)))
                workspace.assert_frozen(request.frozen)
                continue
            workspace.assert_frozen(request.frozen)
            codes = tuple(self.team.verify(VerificationRequest(root, journal, command))
                          for command in (*job.policy.verify, job.policy.red))
            evidence = replace(context, verification_codes=codes,
                               candidate_diff=self.services.repository.diff(baseline, root),
                               verification_logs=journal.verification_logs(len(codes)))
            assessment = self.team.role(RoleRequest(Role.TESTER, root, journal,
                                                   replace(evidence, phase="test_review")))
            if not isinstance(assessment, TestAssessment):
                raise EngineeringError("Tester did not assess candidate")
            review = self.team.role(RoleRequest(Role.REVIEWER, root, journal, replace(
                evidence, phase="final_review", test_assessment=assessment,
                developer_summary=response.description)))
            if not isinstance(review, Review):
                raise EngineeringError("Reviewer did not assess candidate")
            workspace.assert_frozen(request.frozen)
            if (all(code == 0 for code in codes) and self.services.reports.test_approved(assessment)
                    and self.services.reports.review_approved(review)):
                journal.record("accepted-manifest", json.dumps({
                    item.path: item.digest for item in workspace.current_manifest().entries}))
                return "accepted"
            context = replace(context, feedback=Feedback("Correction required", codes,
                                                         assessment, review, evidence.verification_logs))
        journal.record_escalation(Blocker("controller", "Correction budget exhausted",
                                          feedback=context.feedback))
        raise EngineeringError("Correction budget exhausted")
