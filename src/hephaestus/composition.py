"""Concrete assembly is confined to this class."""

from pathlib import Path

from .adapters import LocalVerifier, PiAgent, PiConfig, PiServices, SubprocessRunner
from .audit import ArchitectureAudit, ArchitectureAuditPort, AuditServices
from .audit_contracts import BindingAudit
from .audit_records import RegistryReader
from .boundary_rules import BoundaryInspector
from .cli import Cli
from .collaboration import RoleAuthority, RoleReports
from .configuration import EngineeringLimits
from .domain import Agent, Verifier
from .inventory import FileInventory, InventoryPort
from .policy import Policy
from .ports import (
    CliPort,
    DeliveryServices,
    JournalPort,
    TeamServices,
    WorkflowPort,
    WorkflowServices,
    WorkspacePort,
)
from .prompts import PromptRenderer, PromptText
from .report_codec import PayloadParser, ReportCodec
from .reports import ReviewCriteria
from .repository import GitRepository
from .standards import ContractInspection, Standards
from .syntax_rules import SyntaxInspector, SyntaxPort
from .workflow import Delivery, EngineeringTeam, Journal, Workflow
from .workspace import Workspace, WorkspaceSettings


class Composition:
    def __init__(self, limits: EngineeringLimits | None = None) -> None:
        self.limits = limits if limits is not None else EngineeringLimits()
        self.inventory: InventoryPort = FileInventory()

    def journal_factory(self, root: Path) -> JournalPort:
        return Journal(root, self.limits)

    def workspace_factory(self, root: Path, policy: Policy) -> WorkspacePort:
        return Workspace(root, WorkspaceSettings(policy, self.inventory))

    def build_workflow(self, agent: Agent, verifier: Verifier) -> WorkflowPort:
        reports, authority = RoleReports(ReviewCriteria()), RoleAuthority()
        codec, prompts = ReportCodec(PayloadParser()), PromptRenderer(PromptText())
        team = EngineeringTeam(agent, TeamServices(
            verifier, reports, authority, self.inventory, prompts, codec, self.limits))
        repository = GitRepository(self.limits, self.inventory)
        standards = Standards(self.syntax(), ContractInspection())
        delivery = Delivery(team, DeliveryServices(standards, repository, reports, authority))
        services = WorkflowServices(self.journal_factory, self.workspace_factory, repository,
                                    delivery, reports, authority, standards)
        return Workflow(team, services)

    def compose(self, config: PiConfig, verification: tuple[tuple[str, ...], int]) -> WorkflowPort:
        runner = SubprocessRunner()
        return self.build_workflow(PiAgent(config, PiServices(
            runner, ReportCodec(PayloadParser()), PromptRenderer(PromptText()))),
            LocalVerifier(verification, runner))

    def syntax(self) -> SyntaxPort:
        return SyntaxInspector(self.limits, BoundaryInspector())

    def audit(self, root: Path) -> tuple[str, ...]:
        auditor: ArchitectureAuditPort = ArchitectureAudit(AuditServices(
            RegistryReader(), BindingAudit(), self.syntax()))
        return auditor.audit(root)

    @staticmethod
    def main() -> int:
        cli: CliPort = Cli(Composition())
        return cli.run()


if __name__ == "__main__":
    raise SystemExit(Composition.main())
