"""The only application location permitted to assemble concrete services."""

from pathlib import Path

from .adapters import LocalVerifier, PiAgent, PiConfig, SubprocessRunner
from .domain import Agent, Verifier
from .policy import Policy
from .ports import JournalPort, WorkflowPort, WorkflowServices, WorkspacePort
from .repository import GitRepository
from .standards import Standards
from .workflow import EngineeringTeam, Journal, Workflow
from .workspace import Workspace


def journal_factory(root: Path) -> JournalPort:
    return Journal(root)


def workspace_factory(root: Path, policy: Policy) -> WorkspacePort:
    return Workspace(root, policy)


def build_workflow(agent: Agent, verifier: Verifier) -> WorkflowPort:
    services = WorkflowServices(journal_factory, workspace_factory, Standards(), GitRepository())
    return Workflow(EngineeringTeam(agent, verifier), services)


def compose(config: PiConfig, verification: tuple[tuple[str, ...], int]) -> WorkflowPort:
    runner = SubprocessRunner()
    return build_workflow(PiAgent(config, runner), LocalVerifier(verification, runner))
