from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from hephaestus.configuration.policy import Policy
from hephaestus.interfaces.engineering.behaviour_hierarchy_port import BehaviourHierarchyPort
from hephaestus.interfaces.engineering.behaviour_traceability_port import BehaviourTraceabilityPort
from hephaestus.interfaces.engineering.campaign_port import CampaignPort
from hephaestus.interfaces.engineering.normalization_port import NormalizationPort
from hephaestus.interfaces.repository.journal_port import JournalPort
from hephaestus.interfaces.repository.repository_port import RepositoryPort
from hephaestus.interfaces.repository.workspace_port import WorkspacePort


@dataclass(frozen=True)
class WorkflowServices:
    journal: Callable[[Path], JournalPort]
    workspace: Callable[[Path, Policy], WorkspacePort]
    repository: RepositoryPort
    campaign: CampaignPort
    normalization: NormalizationPort
    traceability: BehaviourTraceabilityPort
    hierarchy: BehaviourHierarchyPort
