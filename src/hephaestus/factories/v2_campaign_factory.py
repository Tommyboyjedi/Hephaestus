from pathlib import Path

from hephaestus.adapters.v2_reasoning_codec import V2ReasoningCodec
from hephaestus.adapters.v2_reasoning_gateway import V2ReasoningGateway
from hephaestus.adapters.v2_wire_reader import V2WireReader
from hephaestus.configuration.verification_requirements import VerificationRequirements
from hephaestus.controllers.v2_campaign import V2Campaign
from hephaestus.controllers.v2_campaign_acceptance import V2CampaignAcceptance
from hephaestus.controllers.v2_campaign_delivery import V2CampaignDelivery
from hephaestus.controllers.v2_normalization_intake import V2NormalizationIntake
from hephaestus.controllers.v2_quality import V2Quality
from hephaestus.controllers.v2_specificator import V2Specificator
from hephaestus.controllers.v2_subdivision import V2Subdivision
from hephaestus.controllers.v2_verification import V2Verification
from hephaestus.data_classes.engineering.v2_campaign_delivery_services import (
    V2CampaignDeliveryServices,
)
from hephaestus.data_classes.engineering.v2_campaign_request import V2CampaignRequest
from hephaestus.data_classes.engineering.v2_campaign_result import V2CampaignResult
from hephaestus.data_classes.engineering.v2_campaign_services import V2CampaignServices
from hephaestus.data_classes.engineering.v2_leaf_factory_settings import V2LeafFactorySettings
from hephaestus.data_classes.engineering.v2_leaf_inputs import V2LeafInputs
from hephaestus.data_classes.engineering.v2_reasoning_settings import V2ReasoningSettings
from hephaestus.data_classes.verification.v2_quality_services import V2QualityServices
from hephaestus.data_classes.verification.v2_verification_services import V2VerificationServices
from hephaestus.factories.v2_leaf_factory import V2LeafFactory
from hephaestus.interfaces.engineering.v2_campaign_port import V2CampaignPort
from hephaestus.interfaces.repository.journal_port import JournalPort
from hephaestus.services.checkpoint_store import CheckpointStore
from hephaestus.services.journal import Journal
from hephaestus.services.quality_plan import QualityPlan
from hephaestus.services.v2_campaign_planner import V2CampaignPlanner
from hephaestus.services.v2_pytest_report import V2PytestReport
from hephaestus.services.v2_specification_builder import V2SpecificationBuilder


class V2CampaignFactory:
    def __init__(self, settings: V2LeafFactorySettings) -> None:
        self.settings = settings

    def run(self, request: V2CampaignRequest, inputs: V2LeafInputs) -> V2CampaignResult:
        limits, inventory = self.settings.limits, self.settings.inventory
        reasoning = V2ReasoningGateway(V2ReasoningCodec(V2WireReader(limits)),
                                       V2ReasoningSettings(inputs.transport, request.journal, limits))
        specificator = V2Specificator(reasoning, V2SpecificationBuilder(limits))
        delivery = V2CampaignDelivery(V2CampaignDeliveryServices(
            inventory, V2LeafFactory(self.settings), inputs, self._journal, V2Subdivision(reasoning, inventory)))
        quality = V2Quality(V2QualityServices(
            inventory, QualityPlan(VerificationRequirements()), self.settings.compliance, inputs.verifier))
        verification = V2Verification(V2VerificationServices(inputs.verifier, inventory, V2PytestReport(limits)))
        intake = V2NormalizationIntake(inventory, verification)
        campaign: V2CampaignPort = V2Campaign(V2CampaignServices(
            inventory, CheckpointStore(inventory), specificator, V2CampaignPlanner(),
            delivery, quality, V2CampaignAcceptance(reasoning, inventory), intake))
        return campaign.run(request)

    def _journal(self, root: Path) -> JournalPort:
        return Journal(root, self.settings.limits)
