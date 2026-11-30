from hephaestus.controllers.artifact_recovery import ArtifactRecovery
from hephaestus.controllers.assignment_campaign import AssignmentCampaign
from hephaestus.controllers.behaviour_campaign import BehaviourCampaign
from hephaestus.controllers.behaviour_verification import BehaviourVerification
from hephaestus.controllers.candidate_checks import CandidateChecks
from hephaestus.controllers.delivery import Delivery
from hephaestus.controllers.focused_delivery import FocusedDelivery
from hephaestus.controllers.focused_preparation import FocusedPreparation
from hephaestus.controllers.functional_preparation import FunctionalPreparation
from hephaestus.controllers.functional_tests import FunctionalTests
from hephaestus.controllers.incremental_refactor import IncrementalRefactor
from hephaestus.controllers.recovery import Recovery
from hephaestus.controllers.refactor_candidate import RefactorCandidate
from hephaestus.controllers.step_delivery import StepDelivery
from hephaestus.controllers.test_dispute_review import TestDisputeReview
from hephaestus.controllers.test_preparation import TestPreparation
from hephaestus.data_classes.engineering.assignment_campaign_services import (
    AssignmentCampaignServices,
)
from hephaestus.data_classes.engineering.behaviour_campaign_services import (
    BehaviourCampaignServices,
)
from hephaestus.data_classes.engineering.behaviour_verification_services import (
    BehaviourVerificationServices,
)
from hephaestus.data_classes.engineering.campaign_factory_services import CampaignFactoryServices
from hephaestus.data_classes.engineering.candidate_check_services import CandidateCheckServices
from hephaestus.data_classes.engineering.delivery_services import DeliveryServices
from hephaestus.data_classes.engineering.focused_delivery_services import FocusedDeliveryServices
from hephaestus.data_classes.engineering.focused_preparation_services import (
    FocusedPreparationServices,
)
from hephaestus.data_classes.engineering.functional_preparation_services import (
    FunctionalPreparationServices,
)
from hephaestus.data_classes.engineering.recovery_services import RecoveryServices
from hephaestus.data_classes.engineering.refactor_candidate_services import (
    RefactorCandidateServices,
)
from hephaestus.data_classes.engineering.refactor_services import RefactorServices
from hephaestus.data_classes.engineering.step_services import StepServices
from hephaestus.data_classes.engineering.test_preparation_services import TestPreparationServices
from hephaestus.interfaces.engineering.campaign_port import CampaignPort
from hephaestus.interfaces.engineering.team_port import TeamPort
from hephaestus.validators.test_assertions import TestAssertions


class CampaignFactory:
    def __init__(self, team: TeamPort, services: CampaignFactoryServices) -> None:
        self.team = team
        self.services = services

    def build(self, regression: bool) -> CampaignPort:
        if regression:
            return self._historical()
        services = self.services
        checks = CandidateChecks(self.team, CandidateCheckServices(
            services.standards, services.compliance, services.quality))
        functional = FunctionalTests(self.team, services.standards)
        assertions = TestAssertions()
        refactor = IncrementalRefactor(self.team, RefactorServices(
            RefactorCandidate(RefactorCandidateServices(
                checks, services.focused_tests, functional, assertions)), services.checkpoints))
        assessment = BehaviourVerification(self.team, BehaviourVerificationServices(
            checks, functional, services.repository, services.reports))
        recovery = ArtifactRecovery(self.team, services.checkpoints)
        tests = FunctionalPreparation(self.team, FunctionalPreparationServices(
            services.focused_tests, functional, refactor, services.checkpoints, recovery, assertions))
        preparation = FocusedPreparation(self.team, FocusedPreparationServices(
            services.authority, services.registry, services.standards, services.checkpoints, tests, recovery))
        delivery = FocusedDelivery(self.team, FocusedDeliveryServices(
            assessment, services.reports, services.checkpoints, services.repository, functional, refactor,
            tests, TestDisputeReview(self.team)))
        return BehaviourCampaign(BehaviourCampaignServices(
            preparation, delivery, assessment, services.checkpoints))

    def _historical(self) -> CampaignPort:
        services = self.services
        recovery = Recovery(self.team, RecoveryServices(services.authority, services.reports,
            services.repository, services.registry, services.standards, services.checkpoints))
        steps = StepDelivery(self.team, StepServices(services.authority, services.standards))
        delivery = Delivery(self.team, DeliveryServices(services.standards, services.compliance,
            services.repository, services.reports, services.quality, recovery, steps, services.checkpoints))
        tests = TestPreparation(self.team, TestPreparationServices(services.checkpoints, services.standards))
        return AssignmentCampaign(self.team, AssignmentCampaignServices(
            delivery, services.reports, services.authority, services.repository, services.registry, tests))
