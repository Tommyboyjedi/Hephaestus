from dataclasses import dataclass

from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.interfaces.engineering.behaviour_hierarchy_port import BehaviourHierarchyPort
from hephaestus.interfaces.engineering.behaviour_traceability_port import BehaviourTraceabilityPort
from hephaestus.interfaces.engineering.focused_tests_port import FocusedTestsPort
from hephaestus.interfaces.engineering.review_facts_port import ReviewFactsPort
from hephaestus.interfaces.engineering.role_authority_port import RoleAuthorityPort
from hephaestus.interfaces.engineering.role_reports_port import RoleReportsPort
from hephaestus.interfaces.engineering.trace_repair_port import TraceRepairPort
from hephaestus.interfaces.engineering.veto_ledger_port import VetoLedgerPort
from hephaestus.interfaces.verification.verification_execution_port import VerificationExecutionPort


@dataclass(frozen=True)
class TeamServices:
    verification: VerificationExecutionPort
    reports: RoleReportsPort
    authority: RoleAuthorityPort
    limits: EngineeringLimits
    facts: ReviewFactsPort
    vetoes: VetoLedgerPort
    traceability: BehaviourTraceabilityPort
    trace_repair: TraceRepairPort
    hierarchy: BehaviourHierarchyPort
    focused_tests: FocusedTestsPort
