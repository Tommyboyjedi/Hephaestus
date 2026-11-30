from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from hephaestus.configuration.policy import Policy
from hephaestus.interfaces.engineering.behaviour_hierarchy_port import BehaviourHierarchyPort
from hephaestus.interfaces.engineering.behaviour_traceability_port import BehaviourTraceabilityPort
from hephaestus.interfaces.engineering.delivery_port import DeliveryPort
from hephaestus.interfaces.engineering.normalization_port import NormalizationPort
from hephaestus.interfaces.engineering.role_authority_port import RoleAuthorityPort
from hephaestus.interfaces.engineering.role_reports_port import RoleReportsPort
from hephaestus.interfaces.engineering.test_preparation_port import TestPreparationPort
from hephaestus.interfaces.repository.journal_port import JournalPort
from hephaestus.interfaces.repository.repository_port import RepositoryPort
from hephaestus.interfaces.repository.workspace_port import WorkspacePort
from hephaestus.interfaces.validation.registry_update_port import RegistryUpdatePort


@dataclass(frozen=True)
class WorkflowServices:
    journal: Callable[[Path], JournalPort]
    workspace: Callable[[Path, Policy], WorkspacePort]
    repository: RepositoryPort
    delivery: DeliveryPort
    reports: RoleReportsPort
    authority: RoleAuthorityPort
    normalization: NormalizationPort
    registry: RegistryUpdatePort
    traceability: BehaviourTraceabilityPort
    test_preparation: TestPreparationPort
    hierarchy: BehaviourHierarchyPort
