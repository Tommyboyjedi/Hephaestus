from pathlib import Path

from hephaestus.adapters.local_verifier import LocalVerifier
from hephaestus.adapters.payload_parser import PayloadParser
from hephaestus.adapters.pi_agent import PiAgent
from hephaestus.adapters.registry_reader import RegistryReader
from hephaestus.adapters.report_codec import ReportCodec
from hephaestus.adapters.subprocess_runner import SubprocessRunner
from hephaestus.configuration.duplication_rules import DuplicationRules
from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.configuration.package_rules import PackageRules
from hephaestus.configuration.pi_config import PiConfig
from hephaestus.configuration.policy import Policy
from hephaestus.configuration.prompt_text import PromptText
from hephaestus.configuration.review_criteria import ReviewCriteria
from hephaestus.configuration.verification_requirements import VerificationRequirements
from hephaestus.controllers.assignment_campaign import AssignmentCampaign
from hephaestus.controllers.behaviour_campaign import BehaviourCampaign
from hephaestus.controllers.behaviour_verification import BehaviourVerification
from hephaestus.controllers.candidate_checks import CandidateChecks
from hephaestus.controllers.delivery import Delivery
from hephaestus.controllers.engineering_team import EngineeringTeam
from hephaestus.controllers.focused_delivery import FocusedDelivery
from hephaestus.controllers.focused_preparation import FocusedPreparation
from hephaestus.controllers.functional_tests import FunctionalTests
from hephaestus.controllers.normalization import Normalization
from hephaestus.controllers.recovery import Recovery
from hephaestus.controllers.repository_intake import RepositoryIntake
from hephaestus.controllers.role_invocation import RoleInvocation
from hephaestus.controllers.step_delivery import StepDelivery
from hephaestus.controllers.test_preparation import TestPreparation
from hephaestus.controllers.verification_runner import VerificationRunner
from hephaestus.controllers.workflow import Workflow
from hephaestus.data_classes.architecture.audit_services import AuditServices
from hephaestus.data_classes.architecture.syntax_services import SyntaxServices
from hephaestus.data_classes.engineering.assignment_campaign_services import (
    AssignmentCampaignServices,
)
from hephaestus.data_classes.engineering.behaviour_campaign_services import (
    BehaviourCampaignServices,
)
from hephaestus.data_classes.engineering.behaviour_verification_services import (
    BehaviourVerificationServices,
)
from hephaestus.data_classes.engineering.candidate_check_services import CandidateCheckServices
from hephaestus.data_classes.engineering.delivery_services import DeliveryServices
from hephaestus.data_classes.engineering.focused_delivery_services import FocusedDeliveryServices
from hephaestus.data_classes.engineering.focused_preparation_services import (
    FocusedPreparationServices,
)
from hephaestus.data_classes.engineering.intake_services import IntakeServices
from hephaestus.data_classes.engineering.invocation_services import InvocationServices
from hephaestus.data_classes.engineering.normalization_services import NormalizationServices
from hephaestus.data_classes.engineering.pi_services import PiServices
from hephaestus.data_classes.engineering.recovery_services import RecoveryServices
from hephaestus.data_classes.engineering.step_services import StepServices
from hephaestus.data_classes.engineering.submission_services import SubmissionServices
from hephaestus.data_classes.engineering.team_services import TeamServices
from hephaestus.data_classes.engineering.test_preparation_services import TestPreparationServices
from hephaestus.data_classes.engineering.verification_services import VerificationServices
from hephaestus.data_classes.engineering.workflow_services import WorkflowServices
from hephaestus.data_classes.engineering.workspace_settings import WorkspaceSettings
from hephaestus.data_classes.repository.context_settings import ContextSettings
from hephaestus.entrypoints.cli import Cli
from hephaestus.interfaces.engineering.agent import Agent
from hephaestus.interfaces.engineering.campaign_port import CampaignPort
from hephaestus.interfaces.engineering.cli_port import CliPort
from hephaestus.interfaces.engineering.workflow_port import WorkflowPort
from hephaestus.interfaces.repository.inventory_port import InventoryPort
from hephaestus.interfaces.repository.journal_port import JournalPort
from hephaestus.interfaces.repository.workspace_port import WorkspacePort
from hephaestus.interfaces.validation.architecture_audit_port import ArchitectureAuditPort
from hephaestus.interfaces.validation.contract_inspection_port import ContractInspectionPort
from hephaestus.interfaces.validation.quality_plan_port import QualityPlanPort
from hephaestus.interfaces.validation.repository_compliance_port import RepositoryCompliancePort
from hephaestus.interfaces.validation.syntax_port import SyntaxPort
from hephaestus.interfaces.verification.verifier import Verifier
from hephaestus.repositories.git_repository import GitRepository
from hephaestus.services.behaviour_hierarchy import BehaviourHierarchy
from hephaestus.services.behaviour_traceability import BehaviourTraceability
from hephaestus.services.checkpoint_store import CheckpointStore
from hephaestus.services.file_inventory import FileInventory
from hephaestus.services.focused_tests import FocusedTests
from hephaestus.services.journal import Journal
from hephaestus.services.prompt_renderer import PromptRenderer
from hephaestus.services.pytest_red_evidence import PytestRedEvidence
from hephaestus.services.quality_plan import QualityPlan
from hephaestus.services.registry_update import RegistryUpdate
from hephaestus.services.repository_context_builder import RepositoryContextBuilder
from hephaestus.services.repository_index import RepositoryIndex
from hephaestus.services.review_audit_facts import ReviewAuditFacts
from hephaestus.services.review_facts import ReviewFacts
from hephaestus.services.role_authority import RoleAuthority
from hephaestus.services.role_reports import RoleReports
from hephaestus.services.role_submission import RoleSubmission
from hephaestus.services.trace_repair import TraceRepair
from hephaestus.services.veto_ledger import VetoLedger
from hephaestus.services.workspace import Workspace
from hephaestus.validators.architecture_audit import ArchitectureAudit
from hephaestus.validators.binding_audit import BindingAudit
from hephaestus.validators.boundary_inspector import BoundaryInspector
from hephaestus.validators.contract_inspection import ContractInspection
from hephaestus.validators.duplication_inspector import DuplicationInspector
from hephaestus.validators.package_dependency_inspector import PackageDependencyInspector
from hephaestus.validators.package_inspector import PackageInspector
from hephaestus.validators.provider_extension import ProviderExtension
from hephaestus.validators.repository_compliance import RepositoryCompliance
from hephaestus.validators.standards import Standards
from hephaestus.validators.syntax_inspector import SyntaxInspector


class Composition:
    def __init__(self, limits: EngineeringLimits | None = None) -> None:
        self.limits = limits if limits is not None else EngineeringLimits()
        self.inventory: InventoryPort = FileInventory()

    def journal_factory(self, root: Path) -> JournalPort:
        return Journal(root, self.limits)

    def workspace_factory(self, root: Path, policy: Policy) -> WorkspacePort:
        return Workspace(root, WorkspaceSettings(policy, self.inventory))

    def build_workflow(self, agent: Agent, verifier: Verifier) -> WorkflowPort:
        return self._build((agent, verifier), False)

    def build_regression_workflow(self, agent: Agent, verifier: Verifier) -> WorkflowPort:
        """Historical assignment-wide tests only; CLI always uses build_workflow."""
        return self._build((agent, verifier), True)

    def _build(self, inputs: tuple[Agent, Verifier], regression: bool) -> WorkflowPort:
        agent, verifier = inputs
        reports, authority = RoleReports(ReviewCriteria()), RoleAuthority()
        codec, prompts = ReportCodec(PayloadParser()), PromptRenderer(PromptText())
        invocation = RoleInvocation(agent, InvocationServices(self.inventory, prompts, codec, self.limits))
        traceability = BehaviourTraceability()
        hierarchy = BehaviourHierarchy()
        verification = VerificationRunner(VerificationServices(verifier, self.inventory, PytestRedEvidence(self.limits), self.limits))
        focused_tests = FocusedTests()
        submission = RoleSubmission(SubmissionServices(reports, authority, ReviewFacts(RegistryReader(), ReviewAuditFacts()),
                                                       traceability, hierarchy, focused_tests))
        team = EngineeringTeam(invocation, TeamServices(
            verification, reports, authority, self.limits, VetoLedger(self.inventory),
            TraceRepair(), hierarchy, submission))
        repository = GitRepository(self.limits, self.inventory)
        standards = Standards(self.syntax(), self.contracts())
        compliance = self.compliance()
        registry = RegistryUpdate(RegistryReader())
        quality: QualityPlanPort = QualityPlan(VerificationRequirements())
        intake = RepositoryIntake(team, IntakeServices(compliance, quality))
        checkpoints = CheckpointStore(self.inventory)
        normalization = Normalization(team, NormalizationServices(compliance, repository, reports,
            standards, registry, quality, intake, authority, checkpoints))
        campaign: CampaignPort
        if regression:
            recovery = Recovery(team, RecoveryServices(authority, reports, repository, registry, standards, checkpoints))
            steps = StepDelivery(team, StepServices(authority, standards))
            delivery = Delivery(team, DeliveryServices(standards, compliance, repository, reports,
                                                       quality, recovery, steps, checkpoints))
            test_preparation = TestPreparation(team, TestPreparationServices(checkpoints, standards))
            campaign = AssignmentCampaign(team, AssignmentCampaignServices(
                delivery, reports, authority, repository, registry, test_preparation))
        else:
            checks = CandidateChecks(team, CandidateCheckServices(standards, compliance, quality))
            functional = FunctionalTests(team)
            assessment = BehaviourVerification(team, BehaviourVerificationServices(
                checks, functional, repository, reports))
            preparation = FocusedPreparation(team, FocusedPreparationServices(
                authority, registry, focused_tests, standards, checkpoints, quality))
            focused_delivery = FocusedDelivery(team, FocusedDeliveryServices(
                assessment, reports, checkpoints, repository))
            campaign = BehaviourCampaign(BehaviourCampaignServices(
                preparation, focused_delivery, assessment, checkpoints))
        services = WorkflowServices(self.journal_factory, self.workspace_factory, repository,
                                    campaign, normalization, traceability, hierarchy)
        return Workflow(team, services)

    def compose(self, config: PiConfig, verification: tuple[tuple[str, ...], int]) -> WorkflowPort:
        runner = SubprocessRunner()
        return self.build_workflow(PiAgent(config, PiServices(
            runner, ReportCodec(PayloadParser()), PromptRenderer(PromptText()), ProviderExtension(),
            RepositoryContextBuilder(ContextSettings(self.limits, self.inventory, RepositoryIndex(self.limits))))),
            LocalVerifier(verification, runner))

    def quality_commands(self, root: Path) -> tuple[tuple[str, ...], ...]:
        plan: QualityPlanPort = QualityPlan(VerificationRequirements())
        return plan.commands(root)

    def contracts(self) -> ContractInspectionPort:
        return ContractInspection(RegistryReader(), BindingAudit())

    def syntax(self) -> SyntaxPort:
        rules = PackageRules()
        return SyntaxInspector(self.limits, SyntaxServices(BoundaryInspector(),
            PackageInspector(rules, PackageDependencyInspector(rules))))

    def compliance(self) -> RepositoryCompliancePort:
        auditor: ArchitectureAuditPort = ArchitectureAudit(AuditServices(
            RegistryReader(), BindingAudit(), self.syntax(), DuplicationInspector(DuplicationRules())))
        return RepositoryCompliance(auditor)

    def audit(self, root: Path) -> tuple[str, ...]:
        return self.compliance().inspect(root)

    @staticmethod
    def main() -> int:
        cli: CliPort = Cli(Composition(), ProviderExtension())
        return cli.run()


if __name__ == "__main__":
    raise SystemExit(Composition.main())
