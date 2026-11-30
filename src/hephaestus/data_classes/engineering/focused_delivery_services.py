from dataclasses import dataclass

from hephaestus.interfaces.engineering.behaviour_verification_port import BehaviourVerificationPort
from hephaestus.interfaces.engineering.functional_preparation_port import FunctionalPreparationPort
from hephaestus.interfaces.engineering.functional_tests_port import FunctionalTestsPort
from hephaestus.interfaces.engineering.refactor_port import RefactorPort
from hephaestus.interfaces.engineering.role_reports_port import RoleReportsPort
from hephaestus.interfaces.engineering.test_dispute_review_port import TestDisputeReviewPort
from hephaestus.interfaces.repository.checkpoint_port import CheckpointPort
from hephaestus.interfaces.repository.repository_port import RepositoryPort


@dataclass(frozen=True)
class FocusedDeliveryServices:
    verification: BehaviourVerificationPort
    reports: RoleReportsPort
    checkpoints: CheckpointPort
    repository: RepositoryPort
    functional: FunctionalTestsPort
    refactor: RefactorPort
    tests: FunctionalPreparationPort
    disputes: TestDisputeReviewPort
