from hephaestus.adapters.registry_reader import RegistryReader
from hephaestus.adapters.v2_reasoning_codec import V2ReasoningCodec
from hephaestus.adapters.v2_reasoning_gateway import V2ReasoningGateway
from hephaestus.adapters.v2_requirement_codec import V2RequirementCodec
from hephaestus.adapters.v2_wire_reader import V2WireReader
from hephaestus.configuration.v2_recovery_policy import V2RecoveryPolicy
from hephaestus.configuration.verification_requirements import VerificationRequirements
from hephaestus.controllers.v2_compliance_findings import V2ComplianceFindings
from hephaestus.controllers.v2_import_normalizer import V2ImportNormalizer
from hephaestus.controllers.v2_leaf_artifact_stages import V2LeafArtifactStages
from hephaestus.controllers.v2_leaf_dispatch import V2LeafDispatch
from hephaestus.controllers.v2_leaf_gate_stages import V2LeafGateStages
from hephaestus.controllers.v2_leaf_runner import V2LeafRunner
from hephaestus.controllers.v2_package_review import V2PackageReview
from hephaestus.controllers.v2_package_tests import V2PackageTests
from hephaestus.controllers.v2_source_refactor import V2SourceRefactor
from hephaestus.controllers.v2_static_checks import V2StaticChecks
from hephaestus.controllers.v2_test_refactor import V2TestRefactor
from hephaestus.controllers.v2_verification import V2Verification
from hephaestus.data_classes.architecture.v2_design_services import V2DesignServices
from hephaestus.data_classes.engineering.v2_compliance_finding_services import (
    V2ComplianceFindingServices,
)
from hephaestus.data_classes.engineering.v2_import_normalization_services import (
    V2ImportNormalizationServices,
)
from hephaestus.data_classes.engineering.v2_leaf_artifact_services import V2LeafArtifactServices
from hephaestus.data_classes.engineering.v2_leaf_factory_settings import V2LeafFactorySettings
from hephaestus.data_classes.engineering.v2_leaf_gate_services import V2LeafGateServices
from hephaestus.data_classes.engineering.v2_leaf_inputs import V2LeafInputs
from hephaestus.data_classes.engineering.v2_leaf_request import V2LeafRequest
from hephaestus.data_classes.engineering.v2_leaf_result import V2LeafResult
from hephaestus.data_classes.engineering.v2_leaf_run_services import V2LeafRunServices
from hephaestus.data_classes.engineering.v2_package_test_services import V2PackageTestServices
from hephaestus.data_classes.engineering.v2_reasoning_settings import V2ReasoningSettings
from hephaestus.data_classes.engineering.v2_source_refactor_services import (
    V2SourceRefactorServices,
)
from hephaestus.data_classes.engineering.v2_test_refactor_services import V2TestRefactorServices
from hephaestus.data_classes.verification.v2_static_check_services import V2StaticCheckServices
from hephaestus.data_classes.verification.v2_verification_services import V2VerificationServices
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.v2_leaf_runner_port import V2LeafRunnerPort
from hephaestus.services.checkpoint_store import CheckpointStore
from hephaestus.services.quality_plan import QualityPlan
from hephaestus.services.v2_artifact_writer import V2ArtifactWriter
from hephaestus.services.v2_composition_renderer import V2CompositionRenderer
from hephaestus.services.v2_design_compiler import V2DesignCompiler
from hephaestus.services.v2_diagnostic_reader import V2DiagnosticReader
from hephaestus.services.v2_existing_source_design import V2ExistingSourceDesign
from hephaestus.services.v2_implementation_compiler import V2ImplementationCompiler
from hephaestus.services.v2_leaf_recovery import V2LeafRecovery
from hephaestus.services.v2_leaf_transition import V2LeafTransition
from hephaestus.services.v2_protocol_shape_reader import V2ProtocolShapeReader
from hephaestus.services.v2_pytest_report import V2PytestReport
from hephaestus.services.v2_symbol_catalog import V2SymbolCatalog
from hephaestus.services.v2_test_body import V2TestBody
from hephaestus.services.v2_test_compiler import V2TestCompiler
from hephaestus.services.v2_test_judgment import V2TestJudgment
from hephaestus.services.v2_test_repair_compiler import V2TestRepairCompiler
from hephaestus.services.verification_view import VerificationView


class V2LeafFactory:
    def __init__(self, settings: V2LeafFactorySettings) -> None:
        self.settings = settings

    def run(self, request: V2LeafRequest, inputs: V2LeafInputs) -> V2LeafResult:
        if inputs.pi_settings is not None:
            raise EngineeringError("V2 PI settings must be initialized at the campaign boundary")
        inventory, limits = self.settings.inventory, self.settings.limits
        views = VerificationView(inventory, inputs.verification_jobs_root)
        registry, symbols = RegistryReader(), V2SymbolCatalog()
        reasoning = V2ReasoningGateway(V2ReasoningCodec(V2WireReader(limits), V2RequirementCodec(V2WireReader(limits))),
                                       V2ReasoningSettings(inputs.transport, request.journal, limits, inputs.pi))
        writer = V2ArtifactWriter(inventory)
        quality = QualityPlan(VerificationRequirements())
        normalizer = V2ImportNormalizer(V2ImportNormalizationServices(inventory, writer, quality, inputs.verifier, views))
        package_tests = V2PackageTests(V2PackageTestServices(
            inventory, reasoning, symbols, V2TestCompiler(symbols, V2TestBody()), writer, normalizer))
        artifacts = V2LeafArtifactStages(V2LeafArtifactServices(
            inventory, registry, reasoning, V2DesignCompiler(registry, V2DesignServices(V2ProtocolShapeReader(), V2CompositionRenderer(), V2ExistingSourceDesign())),
            package_tests, V2ImplementationCompiler(), writer))
        verification = V2Verification(V2VerificationServices(inputs.verifier, inventory, V2PytestReport(limits), views))
        recovery = V2RecoveryPolicy()
        static = V2StaticChecks(V2StaticCheckServices(
            inventory, quality, inputs.verifier, V2DiagnosticReader(), views))
        findings = V2ComplianceFindings(V2ComplianceFindingServices(
            writer, self.settings.syntax, self.settings.compliance, static))
        refactor = V2SourceRefactor(V2SourceRefactorServices(
            inventory, reasoning, V2ImplementationCompiler(), writer, findings, recovery))
        test_refactor = V2TestRefactor(V2TestRefactorServices(
            inventory, reasoning, V2TestRepairCompiler(V2TestBody()), writer, self.settings.syntax, recovery, findings))
        gates = V2LeafGateStages(V2LeafGateServices(
            V2PackageReview(reasoning, inventory), verification, V2TestJudgment(),
            findings, self.settings.compliance, refactor, test_refactor))
        runner: V2LeafRunnerPort = V2LeafRunner(V2LeafRunServices(
            inventory, CheckpointStore(inventory), V2LeafTransition(V2LeafRecovery(recovery)),
            V2LeafDispatch(artifacts, gates), recovery))
        return runner.run(request)
