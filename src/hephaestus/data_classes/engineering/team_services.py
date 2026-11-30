from dataclasses import dataclass

from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.interfaces.engineering.behaviour_traceability_port import BehaviourTraceabilityPort
from hephaestus.interfaces.engineering.review_facts_port import ReviewFactsPort
from hephaestus.interfaces.engineering.role_authority_port import RoleAuthorityPort
from hephaestus.interfaces.engineering.role_reports_port import RoleReportsPort
from hephaestus.interfaces.engineering.veto_ledger_port import VetoLedgerPort
from hephaestus.interfaces.repository.inventory_port import InventoryPort
from hephaestus.interfaces.verification.verifier import Verifier


@dataclass(frozen=True)
class TeamServices:
    verifier: Verifier
    reports: RoleReportsPort
    authority: RoleAuthorityPort
    inventory: InventoryPort
    limits: EngineeringLimits
    facts: ReviewFactsPort
    vetoes: VetoLedgerPort
    traceability: BehaviourTraceabilityPort
