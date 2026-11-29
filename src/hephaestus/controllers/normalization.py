import json
import shutil
from dataclasses import replace
from pathlib import Path

from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.engineering.migration_proposal import MigrationProposal
from hephaestus.data_classes.engineering.normalization_request import NormalizationRequest
from hephaestus.data_classes.engineering.normalization_services import NormalizationServices
from hephaestus.data_classes.engineering.registry_update_request import RegistryUpdateRequest
from hephaestus.data_classes.engineering.role_request import RoleRequest
from hephaestus.data_classes.engineering.standards_request import StandardsRequest
from hephaestus.data_classes.engineering.verification_request import VerificationRequest
from hephaestus.data_classes.reports.architect_plan import ArchitectPlan
from hephaestus.data_classes.reports.evidence_context import EvidenceContext
from hephaestus.data_classes.reports.feedback import Feedback
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.data_classes.reports.test_assessment import TestAssessment
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.team_port import TeamPort


class Normalization:
    def __init__(self, team: TeamPort, services: NormalizationServices) -> None:
        self.team = team
        self.services = services

    def run(self, request: NormalizationRequest) -> Path | None:
        root, baseline, journal = request.prepared.candidate, request.prepared.baseline, request.journal
        issues = self.services.compliance.inspect(root)
        context = replace(request.context, task="Normalize entire repository; preserve behaviour. No feature work.",
                          source_scope=("*.py",), test_scope=("*.py",), compliance_findings=issues,
                          verification_logs=journal.verification_logs(len(request.job.policy.verify) + 1))
        journal.record("intake-compliance", json.dumps(issues))
        if not issues:
            review = self._role(request, (Role.REVIEWER, replace(context, phase="intake_review")))
            if self.services.reports.review_approved(review):
                return baseline
            context = replace(context, feedback=Feedback("Intake review rejected",
                              review=review if isinstance(review, Review) else None))
        if request.job.normalization_approved is not True:
            return None
        for attempt in range(request.job.policy.max_attempts):
            if attempt:
                shutil.rmtree(root)
                shutil.copytree(baseline, root)
            context = replace(context, attempt=attempt + 1)
            plan = self._role(request, (Role.ARCHITECT, replace(context, phase="normalization_design")))
            if not isinstance(plan, ArchitectPlan):
                raise EngineeringError("Normalization requires architectural plan")
            scope = self._scope(plan, request.job.policy)
            context = replace(context, architecture=plan, approved_source_paths=scope)
            try:
                self.services.registry.apply(root, RegistryUpdateRequest(baseline, plan, request.job.policy))
                result = self._attempt(request, context)
            except (EngineeringError, SyntaxError) as error:
                if journal.has_escalation():
                    raise
                journal.record("normalization-rejected", json.dumps(str(error)))
                context = replace(context, feedback=Feedback(str(error)))
                continue
            if result is None:
                normalized = request.job.output / "normalized-baseline"
                shutil.copytree(root, normalized)
                journal.record("normalized-manifest", json.dumps({
                    item.path: item.digest for item in request.workspace.current_manifest().entries}))
                return normalized
            context = replace(context, feedback=result)
        raise EngineeringError("Mandatory repository normalization failed; feature work prohibited")
    def _scope(self, plan: ArchitectPlan, policy: Policy) -> tuple[str, ...]:
        scope = plan.source_paths
        for name in scope:
            policy.safe_path(name)
            if (not name.endswith(".py") or any(char in name for char in "*?[]")
                    or policy.is_protected(name)):
                raise EngineeringError("Normalization path outside authority: " + name)
        if len(set(scope)) != len(scope):
            raise EngineeringError("Duplicate normalization scope")
        return scope
    def _role(self, request: NormalizationRequest,
              assignment: tuple[Role, EvidenceContext]) -> RoleResponse:
        role, context = assignment
        return self.team.role(RoleRequest(role, request.prepared.candidate, request.journal, context))

    def _attempt(self, request: NormalizationRequest, context: EvidenceContext) -> Feedback | None:
        root, baseline, journal = request.prepared.candidate, request.prepared.baseline, request.journal
        tests = self._role(request, (Role.TESTER, replace(context, phase="normalization_tests")))
        if not isinstance(tests, FileProposal):
            raise EngineeringError("Normalization tester must propose test migration")
        request.workspace.migrate(MigrationProposal(Role.TESTER, tests, context.approved_source_paths))
        preflight = self._role(request, (Role.REVIEWER, replace(context, phase="normalization_preflight",
            candidate_diff=self.services.repository.diff(baseline, root), test_rationale=tests.description)))
        if not self.services.reports.review_approved(preflight):
            raise EngineeringError("Normalization design rejected")
        source = self._role(request, (Role.DEVELOPER, replace(context, phase="normalization_implementation")))
        if not isinstance(source, FileProposal):
            raise EngineeringError("Normalization developer must propose source migration")
        request.workspace.migrate(MigrationProposal(Role.DEVELOPER, source, context.approved_source_paths))
        issues = self.services.compliance.inspect(root)
        if issues:
            return Feedback("Whole repository remains noncompliant: " + "; ".join(issues))
        if context.architecture is None:
            raise EngineeringError("Missing normalization architecture")
        self.services.standards.check(StandardsRequest(baseline, root, tuple(
            item.path for item in request.workspace.current_manifest().entries
            if item.path.endswith(".py") and not item.path.startswith("tests/")
            and request.workspace.baseline.get(item.path) != item.digest),
            context.architecture.contracts, request.job.policy.exceptions))
        codes = tuple(self.team.verify(VerificationRequest(root, journal, command))
                      for command in (*request.job.policy.verify, request.job.policy.red))
        evidence = replace(context, candidate_diff=self.services.repository.diff(baseline, root),
                           verification_codes=codes, verification_logs=journal.verification_logs(len(codes)))
        assessment = self._role(request, (Role.TESTER, replace(evidence, phase="normalization_test_review")))
        review = self._role(request, (Role.REVIEWER, replace(evidence, phase="normalization_final_review",
                            test_assessment=assessment if isinstance(assessment, TestAssessment) else None)))
        if all(code == 0 for code in codes) and self.services.reports.test_approved(assessment) \
                and self.services.reports.review_approved(review):
            return None
        return Feedback("Normalization verification or independent review rejected", codes,
                        assessment if isinstance(assessment, TestAssessment) else None,
                        review if isinstance(review, Review) else None, evidence.verification_logs)
