import json
from dataclasses import asdict

from hephaestus.configuration.normalization_prompt import NormalizationPrompt
from hephaestus.configuration.prompt_text import PromptText
from hephaestus.data_classes.reports.evidence_context import EvidenceContext
from hephaestus.enums.role import Role


class PromptRenderer:
    def __init__(self, text: PromptText) -> None:
        self.text = text

    def system_prompt(self, role: Role, phase: str) -> str:
        mode = self.text.ADVISORY if phase == "consultation" else ""
        if phase.startswith("normalization_") or phase == "intake_review":
            mode = "\n\nFor this phase the following explicit migration instructions take precedence over ordinary role workflow rules.\n" + NormalizationPrompt().text
        return self.text.COMMON + "\n\n" + self.text.ROLES[role] + "\n\n" + mode

    def render(self, role: Role, evidence: EvidenceContext) -> str:
        return self.system_prompt(role, evidence.phase) + (
            "\n\nAssignment evidence:\n" + json.dumps(asdict(evidence), indent=2, ensure_ascii=False))
