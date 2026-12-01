from pathlib import Path

from tests.controllers.campaign_smoke_agent import CampaignSmokeAgent


class CampaignRefactorAssertions:
    def check(self, output: Path, case: tuple[CampaignSmokeAgent, str]) -> None:
        agent, mode = case
        if mode in ("test_lint", "test_refactor_regression", "test_lint_exhausted", "refactored_oracle_veto"):
            assert agent.calls.count(("tester", "test_functional", "BH-001")) == 1
            assert agent.calls.count(("reviewer", "oracle_review", "BH-001")) == (
                1 if mode == "test_lint_exhausted" else 2)
            assert agent.calls.count(("tester", "test_refactor", "BH-001")) == (
                1 if mode in ("test_lint", "refactored_oracle_veto") else 2)
            assert not list(output.glob("*-behaviour-subdivided.json"))
            if mode in ("test_lint_exhausted", "refactored_oracle_veto"):
                assert not any(call[0] == "developer" for call in agent.calls)
                assert not list(output.glob("*-refactor-accepted.json"))
                if mode == "refactored_oracle_veto":
                    assert "import math" in (output / "candidate/tests/services/test_lower_formatter.py").read_text()
            else:
                assert list(output.glob("*-refactor-accepted.json"))
        if mode in ("source_lint", "source_regression", "source_exhausted"):
            assert agent.calls.count(("developer", "source_functional", "BH-001")) == 1
            assert agent.calls.count(("developer", "source_refactor", "BH-001")) == (1 if mode == "source_lint" else 2)
            assert not list(output.glob("*-behaviour-subdivided.json"))
            if mode == "source_exhausted":
                assert "return value.lower()" in (output / "candidate/src/demo/services/lower_formatter.py").read_text()
            else:
                assert list(output.glob("*-refactor-accepted.json"))
        if mode == "oracle_repair":
            assert agent.calls.count(("tester", "test_functional", "BH-001")) == 2
            assert agent.calls.count(("reviewer", "oracle_review", "BH-001")) == 2
            assert agent.calls.count(("developer", "source_functional", "BH-001")) == 1
        if mode in ("test_dispute", "dispute_unsupported"):
            assert agent.calls.count(("reviewer", "oracle_dispute", "BH-001")) == 1
            assert not list(output.glob("*-behaviour-subdivided.json"))
            if mode == "test_dispute":
                assert agent.calls.count(("tester", "test_functional", "BH-001")) == 1
                assert agent.calls.count(("tester", "test_dispute_repair", "BH-001")) == 1
                assert agent.calls.count(("reviewer", "preflight", "BH-001")) == 2
                assert agent.calls.count(("developer", "source_functional", "BH-001")) == 3
                assert len(list(output.glob("*-test-dispute-authorized.json"))) == 1
            else:
                assert not list(output.glob("*-test-dispute-authorized.json"))
                assert not (output / "candidate/src/demo/services/lower_formatter.py").exists()
