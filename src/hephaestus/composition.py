"""The only application location permitted to assemble concrete services."""

from pathlib import Path

from .adapters import LocalVerifier, PiAgent, PiConfig, SubprocessRunner
from .collaboration import RoleAuthority, RoleReports
from .domain import Agent, Verifier
from .policy import Policy
from .ports import (
    DeliveryServices,
    JournalPort,
    TeamServices,
    WorkflowPort,
    WorkflowServices,
    WorkspacePort,
)
from .repository import GitRepository
from .standards import Standards
from .workflow import Delivery, EngineeringTeam, Journal, Workflow
from .workspace import Workspace


def journal_factory(root: Path) -> JournalPort:
    return Journal(root)


def workspace_factory(root: Path, policy: Policy) -> WorkspacePort:
    return Workspace(root, policy)


def build_workflow(agent: Agent, verifier: Verifier) -> WorkflowPort:
    reports, authority = RoleReports(), RoleAuthority()
    team = EngineeringTeam(agent, TeamServices(verifier, reports, authority))
    repository = GitRepository()
    delivery = Delivery(team, DeliveryServices(Standards(), repository, reports, authority))
    services = WorkflowServices(journal_factory, workspace_factory, repository, delivery,
                                reports, authority)
    return Workflow(team, services)


def compose(config: PiConfig, verification: tuple[tuple[str, ...], int]) -> WorkflowPort:
    runner = SubprocessRunner()
    return build_workflow(PiAgent(config, runner), LocalVerifier(verification, runner))
