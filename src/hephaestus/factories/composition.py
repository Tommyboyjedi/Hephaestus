from collections.abc import Callable
from pathlib import Path

from hephaestus.adapters.local_verifier import LocalVerifier
from hephaestus.adapters.payload_parser import PayloadParser
from hephaestus.adapters.pi_agent import PiAgent
from hephaestus.adapters.registry_reader import RegistryReader
from hephaestus.adapters.report_codec import ReportCodec
from hephaestus.adapters.subprocess_runner import SubprocessRunner
from hephaestus.adapters.v2_reasoning_codec import V2ReasoningCodec
from hephaestus.adapters.v2_reasoning_gateway import V2ReasoningGateway
from hephaestus.adapters.v2_requirement_codec import V2RequirementCodec
from hephaestus.adapters.v2_wire_reader import V2WireReader
from hephaestus.configuration.duplication_rules import DuplicationRules
from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.configuration.package_rules import PackageRules
from hephaestus.configuration.pi_config import PiConfig
from hephaestus.configuration.policy import Policy
from hephaestus.configuration.prompt_text import PromptText
from hephaestus.configuration.review_criteria import ReviewCriteria
from hephaestus.configuration.verification_requirements import VerificationRequirements
from hephaestus.controllers.delivery import Delivery
from hephaestus.controllers.engineering_team import EngineeringTeam
from hephaestus.controllers.normalization import Normalization
from hephaestus.controllers.recovery import Recovery
from hephaestus.controllers.repository_intake import RepositoryIntake
from hephaestus.controllers.role_invocation import RoleInvocation
from hephaestus.controllers.step_delivery import StepDelivery
from hephaestus.controllers.v2_leaf_replay import V2LeafReplay
from hephaestus.controllers.v2_specificator import V2Specificator
from hephaestus.controllers.v2_verification import V2Verification
from hephaestus.controllers.workflow import Workflow
from hephaestus.data_classes.architecture.audit_services import AuditServices
from hephaestus.data_classes.architecture.syntax_services import SyntaxServices
from hephaestus.data_classes.architecture.v2_design_artifacts import V2DesignArtifacts
from hephaestus.data_classes.architecture.v2_design_request import V2DesignRequest
from hephaestus.data_classes.architecture.v2_design_services import V2DesignServices
from hephaestus.data_classes.architecture.v2_symbol import V2Symbol
from hephaestus.data_classes.architecture.v2_symbol_request import V2SymbolRequest
from hephaestus.data_classes.engineering.delivery_services import DeliveryServices
from hephaestus.data_classes.engineering.intake_services import IntakeServices
from hephaestus.data_classes.engineering.invocation_services import InvocationServices
from hephaestus.data_classes.engineering.normalization_services import NormalizationServices
from hephaestus.data_classes.engineering.pi_services import PiServices
from hephaestus.data_classes.engineering.recovery_services import RecoveryServices
from hephaestus.data_classes.engineering.step_services import StepServices
from hephaestus.data_classes.engineering.team_services import TeamServices
from hephaestus.data_classes.engineering.v2_campaign_plan import V2CampaignPlan
from hephaestus.data_classes.engineering.v2_campaign_plan_request import V2CampaignPlanRequest
from hephaestus.data_classes.engineering.v2_campaign_request import V2CampaignRequest
from hephaestus.data_classes.engineering.v2_campaign_result import V2CampaignResult
from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.data_classes.engineering.v2_implementation_request import V2ImplementationRequest
from hephaestus.data_classes.engineering.v2_leaf_factory_settings import V2LeafFactorySettings
from hephaestus.data_classes.engineering.v2_leaf_inputs import V2LeafInputs
from hephaestus.data_classes.engineering.v2_leaf_replay_request import V2LeafReplayRequest
from hephaestus.data_classes.engineering.v2_leaf_request import V2LeafRequest
from hephaestus.data_classes.engineering.v2_leaf_result import V2LeafResult
from hephaestus.data_classes.engineering.v2_leaf_state import V2LeafState
from hephaestus.data_classes.engineering.v2_reasoning_decision import V2ReasoningDecision
from hephaestus.data_classes.engineering.v2_reasoning_settings import V2ReasoningSettings
from hephaestus.data_classes.engineering.v2_rendered_tests import V2RenderedTests
from hephaestus.data_classes.engineering.v2_specification import V2Specification
from hephaestus.data_classes.engineering.v2_specification_request import V2SpecificationRequest
from hephaestus.data_classes.engineering.v2_test_render_request import V2TestRenderRequest
from hephaestus.data_classes.engineering.v2_wire_reply import V2WireReply
from hephaestus.data_classes.engineering.workflow_services import WorkflowServices
from hephaestus.data_classes.engineering.workspace_settings import WorkspaceSettings
from hephaestus.data_classes.reports.file_change import FileChange
from hephaestus.data_classes.repository.context_settings import ContextSettings
from hephaestus.data_classes.verification.v2_test_expectation import V2TestExpectation
from hephaestus.data_classes.verification.v2_test_run import V2TestRun
from hephaestus.data_classes.verification.v2_test_verdict import V2TestVerdict
from hephaestus.data_classes.verification.v2_verification_request import V2VerificationRequest
from hephaestus.data_classes.verification.v2_verification_services import V2VerificationServices
from hephaestus.entrypoints.cli import Cli
from hephaestus.factories.v2_campaign_factory import V2CampaignFactory
from hephaestus.factories.v2_leaf_factory import V2LeafFactory
from hephaestus.interfaces.engineering.agent import Agent
from hephaestus.interfaces.engineering.cli_port import CliPort
from hephaestus.interfaces.engineering.v2_campaign_factory_port import V2CampaignFactoryPort
from hephaestus.interfaces.engineering.v2_campaign_planner_port import V2CampaignPlannerPort
from hephaestus.interfaces.engineering.v2_design_compiler_port import V2DesignCompilerPort
from hephaestus.interfaces.engineering.v2_implementation_compiler_port import (
    V2ImplementationCompilerPort,
)
from hephaestus.interfaces.engineering.v2_leaf_factory_port import V2LeafFactoryPort
from hephaestus.interfaces.engineering.v2_leaf_replay_port import V2LeafReplayPort
from hephaestus.interfaces.engineering.v2_reasoning_codec_port import V2ReasoningCodecPort
from hephaestus.interfaces.engineering.v2_specificator_port import V2SpecificatorPort
from hephaestus.interfaces.engineering.v2_symbol_catalog_port import V2SymbolCatalogPort
from hephaestus.interfaces.engineering.v2_test_compiler_port import V2TestCompilerPort
from hephaestus.interfaces.engineering.workflow_port import WorkflowPort
from hephaestus.interfaces.repository.inventory_port import InventoryPort
from hephaestus.interfaces.repository.journal_port import JournalPort
from hephaestus.interfaces.repository.workspace_port import WorkspacePort
from hephaestus.interfaces.validation.architecture_audit_port import ArchitectureAuditPort
from hephaestus.interfaces.validation.contract_inspection_port import ContractInspectionPort
from hephaestus.interfaces.validation.quality_plan_port import QualityPlanPort
from hephaestus.interfaces.validation.repository_compliance_port import RepositoryCompliancePort
from hephaestus.interfaces.validation.syntax_port import SyntaxPort
from hephaestus.interfaces.verification.v2_test_judgment_port import V2TestJudgmentPort
from hephaestus.interfaces.verification.v2_verification_port import V2VerificationPort
from hephaestus.interfaces.verification.verifier import Verifier
from hephaestus.repositories.git_repository import GitRepository
from hephaestus.services.behaviour_traceability import BehaviourTraceability
from hephaestus.services.checkpoint_store import CheckpointStore
from hephaestus.services.file_inventory import FileInventory
from hephaestus.services.journal import Journal
from hephaestus.services.prompt_renderer import PromptRenderer
from hephaestus.services.quality_plan import QualityPlan
from hephaestus.services.registry_update import RegistryUpdate
from hephaestus.services.repository_context_builder import RepositoryContextBuilder
from hephaestus.services.repository_index import RepositoryIndex
from hephaestus.services.review_facts import ReviewFacts
from hephaestus.services.role_authority import RoleAuthority
from hephaestus.services.role_reports import RoleReports
from hephaestus.services.v2_campaign_planner import V2CampaignPlanner
from hephaestus.services.v2_composition_renderer import V2CompositionRenderer
from hephaestus.services.v2_design_compiler import V2DesignCompiler
from hephaestus.services.v2_existing_source_design import V2ExistingSourceDesign
from hephaestus.services.v2_implementation_compiler import V2ImplementationCompiler
from hephaestus.services.v2_leaf_recovery import V2LeafRecovery
from hephaestus.services.v2_leaf_transition import V2LeafTransition
from hephaestus.services.v2_protocol_shape_reader import V2ProtocolShapeReader
from hephaestus.services.v2_pytest_report import V2PytestReport
from hephaestus.services.v2_specification_builder import V2SpecificationBuilder
from hephaestus.services.v2_symbol_catalog import V2SymbolCatalog
from hephaestus.services.v2_test_body import V2TestBody
from hephaestus.services.v2_test_compiler import V2TestCompiler
from hephaestus.services.v2_test_judgment import V2TestJudgment
from hephaestus.services.verification_view import VerificationView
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
    def v2_smoke_verifier(self, config: PiConfig, verification: tuple[tuple[str, ...], int]) -> Verifier:
        ProviderExtension().arguments(config)
        return LocalVerifier(verification, SubprocessRunner())
    def workspace_factory(self, root: Path, policy: Policy) -> WorkspacePort:
        return Workspace(root, WorkspaceSettings(policy, self.inventory))
    def build_workflow(self, agent: Agent, verifier: Verifier) -> WorkflowPort:
        reports, authority = RoleReports(ReviewCriteria()), RoleAuthority()
        codec, prompts = ReportCodec(PayloadParser()), PromptRenderer(PromptText())
        invocation = RoleInvocation(agent, InvocationServices(self.inventory, prompts, codec, self.limits))
        team = EngineeringTeam(invocation, TeamServices(
            verifier, reports, authority, self.inventory, self.limits, ReviewFacts(RegistryReader()),
            VetoLedger(self.inventory), BehaviourTraceability()))
        repository = GitRepository(self.limits, self.inventory)
        standards = Standards(self.syntax(), self.contracts())
        compliance = self.compliance()
        registry = RegistryUpdate(RegistryReader())
        quality: QualityPlanPort = QualityPlan(VerificationRequirements())
        intake = RepositoryIntake(team, IntakeServices(compliance, quality))
        checkpoints = CheckpointStore(self.inventory)
        normalization = Normalization(team, NormalizationServices(compliance, repository, reports,
            standards, registry, quality, intake, authority, checkpoints))
        recovery = Recovery(team, RecoveryServices(authority, reports, repository, registry, standards, checkpoints))
        steps = StepDelivery(team, StepServices(authority, standards))
        delivery = Delivery(team, DeliveryServices(standards, compliance, repository, reports,
                                                  quality, recovery, steps, checkpoints))
        services = WorkflowServices(self.journal_factory, self.workspace_factory, repository,
                                    delivery, reports, authority, standards, normalization, registry)
        return Workflow(team, services)
    def compose(self, config: PiConfig, verification: tuple[tuple[str, ...], int]) -> WorkflowPort:
        runner = SubprocessRunner()
        return self.build_workflow(PiAgent(config, PiServices(
            runner, ReportCodec(PayloadParser()), PromptRenderer(PromptText()), ProviderExtension(),
            RepositoryContextBuilder(ContextSettings(self.limits, self.inventory, RepositoryIndex(self.limits))))),
            LocalVerifier(verification, runner))
    def replay_v2_leaf(self, request: V2LeafReplayRequest) -> tuple[V2LeafState, ...]:
        replay: V2LeafReplayPort = V2LeafReplay(V2LeafTransition(V2LeafRecovery(request.policy)))
        return replay.replay(request)
    def compile_v2_design(self, request: V2DesignRequest) -> V2DesignArtifacts:
        compiler: V2DesignCompilerPort = V2DesignCompiler(RegistryReader(), V2DesignServices(V2ProtocolShapeReader(), V2CompositionRenderer(), V2ExistingSourceDesign()))
        return compiler.compile(request)
    def compile_v2_implementation(self, request: V2ImplementationRequest) -> FileChange:
        compiler: V2ImplementationCompilerPort = V2ImplementationCompiler()
        return compiler.compile(request)
    def v2_symbols(self, request: V2SymbolRequest) -> tuple[V2Symbol, ...]:
        catalog: V2SymbolCatalogPort = V2SymbolCatalog()
        return catalog.build(request)
    def compile_v2_tests(self, request: V2TestRenderRequest) -> V2RenderedTests:
        compiler: V2TestCompilerPort = V2TestCompiler(V2SymbolCatalog(), V2TestBody())
        return compiler.compile(request)
    def verify_v2_tests(self, request: V2VerificationRequest, verifier: Verifier) -> V2TestRun:
        verification: V2VerificationPort = V2Verification(V2VerificationServices(
            verifier, self.inventory, V2PytestReport(self.limits), VerificationView(self.inventory)))
        return verification.pytest(request)
    def assess_v2_tests(self, run: V2TestRun, expectation: V2TestExpectation) -> V2TestVerdict:
        judgment: V2TestJudgmentPort = V2TestJudgment()
        return judgment.assess(run, expectation)
    def decode_v2_reasoning(self, reply: V2WireReply) -> V2ReasoningDecision:
        codec: V2ReasoningCodecPort = V2ReasoningCodec(V2WireReader(self.limits), V2RequirementCodec(V2WireReader(self.limits)))
        return codec.decode(reply)
    def run_v2_leaf(self, request: V2LeafRequest, inputs: V2LeafInputs) -> V2LeafResult:
        factory: V2LeafFactoryPort = V2LeafFactory(V2LeafFactorySettings(
            self.limits, self.inventory, self.syntax(), self.compliance()))
        return factory.run(request, inputs)
    def run_v2_campaign(self, request: V2CampaignRequest, inputs: V2LeafInputs) -> V2CampaignResult:
        factory: V2CampaignFactoryPort = V2CampaignFactory(V2LeafFactorySettings(
            self.limits, self.inventory, self.syntax(), self.compliance()))
        return factory.run(request, inputs)
    def plan_v2_campaign(self, request: V2CampaignPlanRequest) -> V2CampaignPlan:
        planner: V2CampaignPlannerPort = V2CampaignPlanner()
        return planner.plan(request)
    def specify_v2(self, request: V2SpecificationRequest, transport: Callable[[V2Commission], str]) -> V2Specification:
        specificator: V2SpecificatorPort = V2Specificator(V2ReasoningGateway(
            V2ReasoningCodec(V2WireReader(self.limits), V2RequirementCodec(V2WireReader(self.limits))), V2ReasoningSettings(transport, request.journal, self.limits)),
            V2SpecificationBuilder(self.limits))
        return specificator.specify(V2SpecificationRequest(request.task, request.journal, self.limits))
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
