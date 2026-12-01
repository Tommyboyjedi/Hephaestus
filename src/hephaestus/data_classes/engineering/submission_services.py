from dataclasses import dataclass

from hephaestus.interfaces.engineering.behaviour_hierarchy_port import BehaviourHierarchyPort
from hephaestus.interfaces.engineering.behaviour_traceability_port import BehaviourTraceabilityPort
from hephaestus.interfaces.engineering.focused_tests_port import FocusedTestsPort
from hephaestus.interfaces.engineering.oracle_review_port import OracleReviewPort
from hephaestus.interfaces.engineering.review_facts_port import ReviewFactsPort
from hephaestus.interfaces.engineering.role_authority_port import RoleAuthorityPort
from hephaestus.interfaces.engineering.role_reports_port import RoleReportsPort
from hephaestus.interfaces.engineering.test_scaffold_port import TestScaffoldPort


@dataclass(frozen=True)
class SubmissionServices:
    reports: RoleReportsPort
    authority: RoleAuthorityPort
    facts: ReviewFactsPort
    traceability: BehaviourTraceabilityPort
    hierarchy: BehaviourHierarchyPort
    focused_tests: FocusedTestsPort
    scaffold: TestScaffoldPort
    oracle: OracleReviewPort
