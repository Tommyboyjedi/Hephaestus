from dataclasses import replace
from pathlib import Path

from hephaestus.adapters.registry_reader import RegistryReader
from hephaestus.adapters.subprocess_runner import SubprocessRunner
from hephaestus.adapters.v2_pi_transport import V2PiTransport
from hephaestus.adapters.v2_reasoning_codec import V2ReasoningCodec
from hephaestus.adapters.v2_reasoning_gateway import V2ReasoningGateway
from hephaestus.adapters.v2_requirement_codec import V2RequirementCodec
from hephaestus.adapters.v2_wire_reader import V2WireReader
from hephaestus.configuration.verification_requirements import VerificationRequirements
from hephaestus.controllers.v2_campaign import V2Campaign
from hephaestus.controllers.v2_campaign_acceptance import V2CampaignAcceptance
from hephaestus.controllers.v2_campaign_delivery import V2CampaignDelivery
from hephaestus.controllers.v2_normalization_batch import V2NormalizationBatch
from hephaestus.controllers.v2_normalization_execution import V2NormalizationExecution
from hephaestus.controllers.v2_normalization_intake import V2NormalizationIntake
from hephaestus.controllers.v2_normalization_repair import V2NormalizationRepair
from hephaestus.controllers.v2_quality import V2Quality
from hephaestus.controllers.v2_specificator import V2Specificator
from hephaestus.controllers.v2_subdivision import V2Subdivision
from hephaestus.controllers.v2_verification import V2Verification
from hephaestus.data_classes.architecture.v2_design_services import V2DesignServices
from hephaestus.data_classes.engineering.v2_campaign_delivery_services import (
    V2CampaignDeliveryServices,
)
from hephaestus.data_classes.engineering.v2_campaign_request import V2CampaignRequest
from hephaestus.data_classes.engineering.v2_campaign_result import V2CampaignResult
from hephaestus.data_classes.engineering.v2_campaign_services import V2CampaignServices
from hephaestus.data_classes.engineering.v2_leaf_factory_settings import V2LeafFactorySettings
from hephaestus.data_classes.engineering.v2_leaf_inputs import V2LeafInputs
from hephaestus.data_classes.engineering.v2_legacy_migration_services import (
    V2LegacyMigrationServices,
)
from hephaestus.data_classes.engineering.v2_normalization_batch_services import (
    V2NormalizationBatchServices,
)
from hephaestus.data_classes.engineering.v2_normalization_execution_services import (
    V2NormalizationExecutionServices,
)
from hephaestus.data_classes.engineering.v2_normalization_repair_services import (
    V2NormalizationRepairServices,
)
from hephaestus.data_classes.engineering.v2_pi_services import V2PiServices
from hephaestus.data_classes.engineering.v2_reasoning_settings import V2ReasoningSettings
from hephaestus.data_classes.verification.v2_quality_services import V2QualityServices
from hephaestus.data_classes.verification.v2_verification_services import V2VerificationServices
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.v2_leaf_factory import V2LeafFactory
from hephaestus.interfaces.engineering.v2_campaign_port import V2CampaignPort
from hephaestus.interfaces.repository.journal_port import JournalPort
from hephaestus.services.checkpoint_store import CheckpointStore
from hephaestus.services.journal import Journal
from hephaestus.services.quality_plan import QualityPlan
from hephaestus.services.v2_campaign_planner import V2CampaignPlanner
from hephaestus.services.v2_composition_renderer import V2CompositionRenderer
from hephaestus.services.v2_design_compiler import V2DesignCompiler
from hephaestus.services.v2_existing_source_design import V2ExistingSourceDesign
from hephaestus.services.v2_implementation_compiler import V2ImplementationCompiler
from hephaestus.services.v2_legacy_consumer import V2LegacyConsumer
from hephaestus.services.v2_legacy_migration import V2LegacyMigration
from hephaestus.services.v2_pi_prompt import V2PiPrompt
from hephaestus.services.v2_protocol_shape_reader import V2ProtocolShapeReader
from hephaestus.services.v2_pytest_report import V2PytestReport
from hephaestus.services.v2_registry_adoption import V2RegistryAdoption
from hephaestus.services.v2_specification_builder import V2SpecificationBuilder
from hephaestus.services.verification_view import VerificationView
from hephaestus.validators.provider_extension import ProviderExtension


class V2CampaignFactory:
    def __init__(self, settings: V2LeafFactorySettings) -> None:
        self.settings = settings

    def run(self, request: V2CampaignRequest, inputs: V2LeafInputs) -> V2CampaignResult:
        limits, inventory = self.settings.limits, self.settings.inventory
        if request.policy.limits != limits:
            raise EngineeringError("V2 campaign requires matching engineering limits")
        views = VerificationView(inventory, inputs.verification_jobs_root)
        if inputs.pi_settings is not None:
            settings = inputs.pi_settings
            paths = (settings.working_directory.resolve(), settings.config.agent_dir.resolve(),
                     Path(settings.config.provider_extension).resolve())
            roots = (request.root.resolve(), request.journal.root.resolve())
            if (inputs.pi is not None or settings.journal is not request.journal or settings.limits != limits
                    or any(path.is_relative_to(root) or root.is_relative_to(path)
                           for path in paths for root in roots)):
                raise EngineeringError("V2 PI campaign requires isolated working directory and matching journal")
            inputs = replace(inputs, pi=V2PiTransport(settings, V2PiServices(
                SubprocessRunner(), ProviderExtension(), V2PiPrompt())), pi_settings=None)
        reasoning = V2ReasoningGateway(V2ReasoningCodec(V2WireReader(limits), V2RequirementCodec(V2WireReader(limits))),
                                       V2ReasoningSettings(inputs.transport, request.journal, limits, inputs.pi))
        specificator = V2Specificator(reasoning, V2SpecificationBuilder(limits))
        delivery = V2CampaignDelivery(V2CampaignDeliveryServices(
            inventory, V2LeafFactory(self.settings), inputs, self._journal, V2Subdivision(reasoning, inventory)))
        quality = V2Quality(V2QualityServices(
            inventory, QualityPlan(VerificationRequirements()), self.settings.compliance, inputs.verifier, views))
        verification = V2Verification(V2VerificationServices(inputs.verifier, inventory, V2PytestReport(limits), views))
        intake = V2NormalizationIntake(inventory, verification)
        checkpoints = CheckpointStore(inventory)
        design = V2DesignCompiler(RegistryReader(), V2DesignServices(
            V2ProtocolShapeReader(), V2CompositionRenderer(), V2ExistingSourceDesign()))
        repair = V2NormalizationRepair(V2NormalizationRepairServices(
            design, V2ImplementationCompiler(), reasoning, self.settings.syntax))
        batch = V2NormalizationBatch(V2NormalizationBatchServices(
            inventory, repair, self.settings.compliance, verification,
            V2RegistryAdoption(RegistryReader(), V2ProtocolShapeReader()),
            V2LegacyMigration(V2LegacyMigrationServices(
                RegistryReader(), V2ProtocolShapeReader(), V2LegacyConsumer()))))
        normalization = V2NormalizationExecution(V2NormalizationExecutionServices(
            inventory, checkpoints, batch, verification, quality, reasoning))
        campaign: V2CampaignPort = V2Campaign(V2CampaignServices(
            inventory, checkpoints, specificator, V2CampaignPlanner(),
            delivery, quality, V2CampaignAcceptance(reasoning, inventory), intake, normalization))
        return campaign.run(request)

    def _journal(self, root: Path) -> JournalPort:
        return Journal(root, self.settings.limits)
