import json
import logging
import shutil
from pathlib import Path
from typing import Never

from .collaboration import escalation, review_evidence, validate_advice, validate_report
from .domain import Agent, Assignment, EngineeringError, Role, Verifier
from .ports import Job, JournalPort, TeamPort, WorkflowServices, WorkspacePort
from .prompts import prompt
from .standards import parse_contracts
from .workspace import manifest

logger = logging.getLogger(__name__)


class Journal:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.index = 0

    def record(self, name: str, data: object) -> Path:
        self.index += 1
        path = self.root / f"{self.index:03d}-{name}.json"
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        return path

    def verification_logs(self, count: int) -> list[str]:
        paths = sorted(self.root.glob("*-verification.json"))[-count:]
        logs = [path.read_text() for path in paths]
        if len(paths) != count or sum(len(log) for log in logs) > 400_000:
            raise EngineeringError("Verification evidence missing or exceeds review budget")
        return logs

    def record_escalation(self, details: dict[str, object]) -> None:
        report = {**details, "target": "operator", "action": "resolve and commission a new run"}
        self.record("escalation", report)
        (self.root / "escalation.json").write_text(json.dumps(report, indent=2))

    def has_escalation(self) -> bool:
        return (self.root / "escalation.json").exists()


class EngineeringTeam:
    def __init__(self, agent: Agent, verifier: Verifier) -> None:
        self.agent = agent
        self.verifier = verifier

    def role(self, assignment: tuple[Role, Path], context: tuple[JournalPort, dict[str, object]]
             ) -> dict[str, object]:
        role, root = assignment
        journal, evidence = context
        handover = dict(evidence)
        history: list[dict[str, object]] = []
        for attempt in range(3):
            response = self._invoke(assignment, (journal, handover))
            route = escalation(role, response)
            if route is None:
                validate_report(role, response)
                return response
            target, reason = route
            journal.record("handover", {"source": role.value, "target": target, "reason": reason})
            if target == "operator":
                block(journal, {"source": role.value, "reason": reason})
            if attempt == 2:
                block(journal, {"source": role.value, "reason": "Consultation budget exhausted"})
            advice = self._invoke((Role(target), root), (journal, {
                **evidence, "phase": "consultation", "requester": role.value, "question": reason,
            }))
            validate_advice(advice)
            if advice["requires_operator"] is True:
                block(journal, {"source": target, "reason": str(advice["advice"])})
            history.append({"role": target, "question": reason, "advice": advice["advice"]})
            handover["consultations"] = history
        raise AssertionError("Unreachable consultation state")

    def _invoke(self, assignment: tuple[Role, Path],
                context: tuple[JournalPort, dict[str, object]]) -> dict[str, object]:
        role, root = assignment
        journal, evidence = context
        before = manifest(root)
        # Agents read a disposable copy, never the canonical candidate via their working directory.
        view = journal.root / "agent-view"
        if view.exists():
            shutil.rmtree(view)
        shutil.copytree(root, view)
        path = journal.record(role.value + "-input", evidence).with_suffix(".raw")
        instruction = prompt(role, evidence)
        path.with_suffix(".prompt").write_text(instruction, encoding="utf-8")
        try:
            response = self.agent.execute(Assignment(
                role, view, instruction, path, str(evidence.get("phase", "assignment"))))
            journal.record(role.value + "-output", response)
        finally:
            shutil.rmtree(view)
        if manifest(root) != before:
            raise EngineeringError("Agent modified canonical candidate")
        return response

    def verify(self, command: tuple[str, ...], context: tuple[Path, JournalPort]) -> int:
        root, journal = context
        before = manifest(root)
        target = journal.root / "verification-view"
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(root, target)
        try:
            result = self.verifier.execute(command, target)
            journal.record("verification", {"command": command, "code": result.code,
                                            "output": result.output})
            after = manifest(target)
            if any(after.get(name) != digest for name, digest in before.items()):
                raise EngineeringError("Verifier modified tracked inputs in its execution view")
        finally:
            shutil.rmtree(target)
        if manifest(root) != before:
            raise EngineeringError("Verifier modified canonical candidate")
        return result.code


class Workflow:
    def __init__(self, team: TeamPort, services: WorkflowServices) -> None:
        self.team = team
        self.services = services

    def run(self, job: Job) -> str:
        if job.output.resolve().is_relative_to(job.repository.resolve()):
            raise EngineeringError("Output must be outside the target repository")
        job.output.mkdir(mode=0o700, parents=True, exist_ok=False)
        journal: JournalPort = self.services.journal(job.output)
        try:
            result = self._run(job, journal)
        except Exception as error:
            # Terminal workflow boundary: report failures, never accept incomplete work.
            logger.exception("Engineering workflow failed")
            result = "blocked"
            journal.record("failure", {"type": type(error).__name__, "message": str(error)})
            if not journal.has_escalation():
                journal.record_escalation({"source": "controller", "reason": str(error)})
        journal.record("final", {"status": result})
        (job.output / "status.json").write_text(json.dumps({"status": result}))
        return result

    def _run(self, job: Job, journal: JournalPort) -> str:
        prepared = self.services.repository.prepare(job)
        baseline, root, sha = prepared.baseline, prepared.candidate, prepared.revision
        workspace: WorkspacePort = self.services.workspace(root, job.policy)
        context: dict[str, object] = {"task": job.task, "revision": sha,
                                      "source_scope": job.policy.source,
                                      "test_scope": job.policy.tests,
                                      "immutable": job.policy.immutable,
                                      "approved_exceptions": job.policy.exceptions,
                                      "approved_project_policy": self.services.repository.authority(
                                          baseline, job.policy.authority)}
        for command in (*job.policy.verify, job.policy.red):
            if self.team.verify(command, (baseline, journal)) != 0:
                raise EngineeringError("Baseline verification failed")
        plan = self.team.role((Role.ARCHITECT, root), (journal, {**context, "phase": "design"}))
        if not isinstance(plan.get("design"), str) or not plan["design"]:
            raise EngineeringError("Architect did not produce design")
        contracts = parse_contracts(plan.get("contracts"))
        context["architecture"] = plan
        tests = self.team.role((Role.TESTER, root), (journal, {**context, "phase": "test_design"}))
        workspace.apply(Role.TESTER, tests)
        frozen = workspace.freeze_tests()
        # Explicitly freeze tester additions even if source scope overlaps.
        frozen.update({name: digest for name, digest in workspace.current_manifest().items()
                       if name not in workspace.baseline})
        if self.team.verify(job.policy.red, (root, journal)) not in job.policy.red_codes:
            raise EngineeringError("New tests did not produce expected red result")
        context["test_rationale"] = tests["rationale"]
        context["red_evidence"] = journal.verification_logs(1)
        preflight = self.team.role((Role.REVIEWER, root), (journal, {
            **context, "phase": "preflight",
            "candidate_diff": self.services.repository.diff(baseline, root),
        }))
        if not approved(preflight):
            block(journal, {"source": "reviewer", "reason": "Preflight rejected",
                            "review": preflight})
        context["preflight"] = preflight
        context["feedback"] = "New tests frozen; baseline green, new tests red; preflight approved."
        for attempt in range(job.policy.max_attempts):
            context["attempt"] = attempt + 1
            response = self.team.role((Role.DEVELOPER, root), (journal, {
                **context, "phase": "implementation"}))
            try:
                workspace.apply(Role.DEVELOPER, response)
                changed = tuple(name for name, digest in workspace.current_manifest().items()
                                if workspace.baseline.get(name) != digest
                                and name not in frozen)
                self.services.standards.check((baseline, root), (changed, contracts, job.policy.exceptions))
            except (EngineeringError, SyntaxError) as error:
                context["feedback"] = str(error)
                journal.record("rejected", context["feedback"])
                workspace.assert_frozen(frozen)
                continue
            workspace.assert_frozen(frozen)
            codes = [self.team.verify(command, (root, journal))
                     for command in (*job.policy.verify, job.policy.red)]
            review = self.team.role((Role.REVIEWER, root), (journal, {
                **context, "phase": "final_review", "verification_codes": codes,
                "developer_summary": response["summary"],
                "candidate_diff": self.services.repository.diff(baseline, root),
                "verification_logs": journal.verification_logs(len(codes))}))
            workspace.assert_frozen(frozen)
            if all(code == 0 for code in codes) and approved(review):
                journal.record("accepted-manifest", workspace.current_manifest())
                return "accepted"
            context["feedback"] = {"verification_codes": codes, "review": review,
                                   "logs": journal.verification_logs(len(codes))}
        block(journal, {"source": "controller", "reason": "Correction budget exhausted",
                        "feedback": context["feedback"]})


def block(journal: JournalPort, details: dict[str, object]) -> Never:
    journal.record_escalation(details)
    raise EngineeringError(str(details["reason"]))


def approved(review: dict[str, object]) -> bool:
    solid = review.get("solid")
    return (review.get("verdict") == "approve" and review.get("findings") == []
            and isinstance(solid, dict) and set(solid) == set("SOLID")
            and all(value is True for value in solid.values())
            and review.get("polymorphism") is True and review.get("test_adequacy") is True
            and review_evidence(review))

