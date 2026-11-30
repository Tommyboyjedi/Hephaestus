import re

import pytest

from hephaestus.configuration.prompt_text import PromptText
from hephaestus.configuration.review_criteria import ReviewCriteria
from hephaestus.enums.role import Role
from hephaestus.services.prompt_renderer import PromptRenderer


class TestEngineeringChecklist:
    @pytest.mark.parametrize(("role", "phase", "focus"), [
        (Role.ARCHITECT, "design", "DESIGN CHECK"),
        (Role.TESTER, "test_design", "TESTER CHECK"),
        (Role.TESTER, "test_review", "TESTER CHECK"),
        (Role.DEVELOPER, "implementation", "DEVELOPER CHECK"),
        (Role.REVIEWER, "intake_review", "REVIEWER CHECK"),
        (Role.REVIEWER, "preflight", "REVIEWER CHECK"),
        (Role.REVIEWER, "final_review", "REVIEWER CHECK"),
        (Role.ARCHITECT, "consultation", "DESIGN CHECK"),
    ])
    def test_all_engineering_roles_receive_every_numbered_rule(self, role: Role, phase: str, focus: str) -> None:
        prompt = PromptRenderer(PromptText()).system_prompt(role, phase)
        assert tuple(re.findall(r"^ENG-\d{3}(?= )", prompt, re.MULTILINE)) == ReviewCriteria().engineering_rules
        assert focus in prompt
        assert "mandatory Ruff checks" in prompt
        assert "90% branch coverage" in prompt
        assert "Do not add checklist keys" in prompt
        assert "Never weaken established" in prompt

    def test_tester_check_addresses_observed_lint_and_authority_defects(self) -> None:
        prompt = PromptRenderer(PromptText()).system_prompt(Role.TESTER, "test_design")
        for requirement in ("F401", "UP037", "B009", "typed signatures", "assertion-before-import",
                            "byte-for-byte preservation", "No unused setup"):
            assert requirement in prompt

    @pytest.mark.parametrize("phase", ["specification", "behaviour_split"])
    def test_specificator_does_not_receive_technical_checklist(self, phase: str) -> None:
        prompt = PromptRenderer(PromptText()).system_prompt(Role.SPECIFICATOR, phase)
        assert "MANDATORY ENGINEERING CHECKLIST" not in prompt
        assert "ENG-001" not in prompt
        assert "Ruff" not in prompt
