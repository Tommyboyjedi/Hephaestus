from dataclasses import dataclass

from hephaestus.interfaces.engineering.candidate_checks_port import CandidateChecksPort
from hephaestus.interfaces.engineering.focused_tests_port import FocusedTestsPort
from hephaestus.interfaces.engineering.functional_tests_port import FunctionalTestsPort
from hephaestus.interfaces.validation.test_assertions_port import TestAssertionsPort


@dataclass(frozen=True)
class RefactorCandidateServices:
    checks: CandidateChecksPort
    focused_tests: FocusedTestsPort
    functional: FunctionalTestsPort
    assertions: TestAssertionsPort
