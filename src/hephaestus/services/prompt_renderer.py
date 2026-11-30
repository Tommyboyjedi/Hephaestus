import json
from dataclasses import asdict

from hephaestus.configuration.intake_prompt import IntakePrompt
from hephaestus.configuration.normalization_prompt import NormalizationPrompt
from hephaestus.configuration.prompt_text import PromptText
from hephaestus.configuration.recovery_prompt import RecoveryPrompt
from hephaestus.data_classes.reports.evidence_context import EvidenceContext
from hephaestus.enums.role import Role


class PromptRenderer:
    def __init__(self, text: PromptText) -> None:
        self.text = text

    def system_prompt(self, role: Role, phase: str) -> str:
        mode = self.text.ADVISORY if phase == "consultation" else ""
        if phase.startswith("normalization_"):
            mode = NormalizationPrompt().text
        recovery = RecoveryPrompt()
        intake = IntakePrompt()
        modes = {"intake_review": intake.review, "intake_challenge": intake.challenge,
                 "design": recovery.planning, "recovery_diagnosis": recovery.diagnosis,
                 "recovery_design": recovery.planning + "\n" + recovery.replan,
                 "recovery_test_design": recovery.tests, "implementation_step": recovery.implementation,
                 "recovery_preflight": recovery.preflight}
        mode = modes.get(phase, mode)
        return self.text.COMMON + "\n\n" + self.text.ROLES[role] + "\n\n" + mode

    def render(self, role: Role, evidence: EvidenceContext) -> str:
        return self.system_prompt(role, evidence.phase) + (
            "\n\nAssignment evidence:\n" + json.dumps(asdict(evidence), indent=2, ensure_ascii=False))
