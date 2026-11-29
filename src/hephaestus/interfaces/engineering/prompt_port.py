from typing import Protocol

from hephaestus.data_classes.reports.evidence_context import EvidenceContext
from hephaestus.enums.role import Role


class PromptPort(Protocol):
    def system_prompt(self, role: Role, phase: str) -> str: ...
    def render(self, role: Role, evidence: EvidenceContext) -> str: ...
