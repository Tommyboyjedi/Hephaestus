import json

import pytest

from hephaestus.configuration.prompt_text import PromptText
from hephaestus.data_classes.reports.behaviour import Behaviour
from hephaestus.data_classes.reports.evidence_context import EvidenceContext
from hephaestus.data_classes.repository.authority_documents import AuthorityDocuments
from hephaestus.enums.role import Role
from hephaestus.services.prompt_renderer import PromptRenderer


class TestStagedPrompt:
    @pytest.mark.parametrize(("role", "phase"), [
        (Role.TESTER, "test_functional"), (Role.TESTER, "test_refactor"),
        (Role.DEVELOPER, "source_functional"), (Role.DEVELOPER, "source_refactor"),
        (Role.REVIEWER, "oracle_review"), (Role.REVIEWER, "oracle_dispute"),
    ])
    def test_scoped_handover_retains_authority_and_omits_campaign_history(self, role: Role, phase: str) -> None:
        context = EvidenceContext("Exact original task", "revision", ("src/**",), ("tests/**",),
                                  ("pyproject.toml",), (), AuthorityDocuments(), phase=phase,
                                  active_behaviour=Behaviour("BH-001", "input", "run", "result", ("REQ-001",)),
                                  approved_source_paths=("src/value.py",), refactor_target="F401 unused import",
                                  report_correction="precise correction", candidate_diff="Unrelated giant diff")
        prompt = PromptRenderer(PromptText()).render(role, context)
        system, handover = prompt.split("Assignment evidence:\n", 1)
        evidence = json.loads(handover)
        assert "MANDATORY ENGINEERING CHECKLIST" not in system
        assert evidence["task"] == context.task
        assert evidence["active_behaviour"]["id"] == "BH-001"
        assert evidence["approved_source_paths"] == ["src/value.py"]
        assert evidence["immutable"] == ["pyproject.toml"]
        assert evidence["refactor_target"] == context.refactor_target
        assert evidence["report_correction"] == context.report_correction
        assert "candidate_diff" not in evidence and "completed_behaviours" not in evidence
        assert "approved_project_policy" in evidence

    def test_independent_final_review_retains_full_standards(self) -> None:
        prompt = PromptRenderer(PromptText()).system_prompt(Role.REVIEWER, "final_review")
        assert "MANDATORY ENGINEERING CHECKLIST" in prompt
        assert "ENG-001" in prompt and "ENG-022" in prompt

    def test_functional_and_dispute_schemas_are_separate(self) -> None:
        renderer = PromptRenderer(PromptText())
        functional = renderer.system_prompt(Role.TESTER, "test_functional")
        repair = renderer.system_prompt(Role.TESTER, "test_dispute_repair")
        oracle = renderer.system_prompt(Role.REVIEWER, "oracle_review")
        assert '{"tests":' in functional and '"trace":' not in functional
        assert '"trace":' in repair and '{"tests":' not in repair
        assert '"correct_expectations":true' in oracle and '"findings":' not in oracle
