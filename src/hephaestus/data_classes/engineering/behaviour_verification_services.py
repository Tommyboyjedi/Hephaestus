from dataclasses import dataclass

from hephaestus.interfaces.engineering.candidate_checks_port import CandidateChecksPort
from hephaestus.interfaces.engineering.functional_tests_port import FunctionalTestsPort
from hephaestus.interfaces.engineering.role_reports_port import RoleReportsPort
from hephaestus.interfaces.repository.repository_port import RepositoryPort


@dataclass(frozen=True)
class BehaviourVerificationServices:
    checks: CandidateChecksPort
    functional: FunctionalTestsPort
    repository: RepositoryPort
    reports: RoleReportsPort
