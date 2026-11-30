import json
from dataclasses import replace
from pathlib import Path

import pytest

from hephaestus.adapters.payload_parser import PayloadParser
from hephaestus.adapters.pi_agent import PiAgent
from hephaestus.adapters.report_codec import ReportCodec
from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.configuration.pi_config import PiConfig
from hephaestus.configuration.prompt_text import PromptText
from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.engineering.pi_services import PiServices
from hephaestus.data_classes.reports.escalation import Escalation
from hephaestus.data_classes.reports.rejected_report import RejectedReport
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.repository.context_settings import ContextSettings
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.services.file_inventory import FileInventory
from hephaestus.services.prompt_renderer import PromptRenderer
from hephaestus.services.repository_context_builder import RepositoryContextBuilder
from hephaestus.services.repository_index import RepositoryIndex
from hephaestus.validators.provider_extension import ProviderExtension
from tests.adapters.context_runner import ContextRunner


class TestContextRetrieval:
    def _agent(self, root: Path, runner: ContextRunner) -> PiAgent:
        limits = replace(EngineeringLimits(), context_initial_pages=0, context_requests=1)
        return PiAgent(PiConfig("pi", "bridge", "maxi", 30, root), PiServices(
            runner, ReportCodec(PayloadParser()), PromptRenderer(PromptText()), ProviderExtension(),
            RepositoryContextBuilder(ContextSettings(limits, FileInventory(), RepositoryIndex(limits)))))

    def test_retrieval_is_controller_owned_and_evidence_accumulates(self, tmp_path: Path) -> None:
        root = tmp_path / "view"
        root.mkdir()
        (root / "report.py").write_text("unique evidence")
        runner = ContextRunner(('{"context_request":{"path":"report.py","offset":0}}',
                                '{"blocked":"fixture"}'))
        result = self._agent(root, runner).execute(
            Assignment(Role.ARCHITECT, root, "task", tmp_path / "result.raw"))
        assert result == Escalation("operator", "fixture", True)
        assert len(runner.requests) == 2
        assert "unique evidence" not in runner.requests[0].stdin
        assert "unique evidence" in runner.requests[1].stdin
        assert all("--no-tools" in spec.argv and "--tools" not in spec.argv for spec in runner.requests)
        assert runner.requests[1].timeout <= runner.requests[0].timeout
        assert (tmp_path / "result.context-1-1.raw").exists()
        metrics = [json.loads(p.read_text()) for p in sorted(tmp_path.glob("*.call-*.metrics.json"))]
        assert [m["context_requests"] for m in metrics] == [0, 1]

    def test_retry_cannot_reset_retrieval_budget(self, tmp_path: Path) -> None:
        root = tmp_path / "view"
        root.mkdir()
        (root / "report.py").write_text("evidence")
        runner = ContextRunner(('{"context_request":{"path":"report.py","offset":0}}',))
        with pytest.raises(EngineeringError, match="budget exhausted"):
            self._agent(root, runner).execute(
                Assignment(Role.ARCHITECT, root, "task", tmp_path / "result.raw"))
        assert len(runner.requests) == 3
        assert "evidence" in runner.requests[-1].stdin
        assert "Failure diagnostic" in runner.requests[-1].stdin

    @pytest.mark.parametrize("raw", [
        '{"context_request":{"path":"x","offset":true}}',
        '{"context_request":{"search":"x","path":"y"}}',
        '{"context_request":{"path":"x","offset":-1}}',
        '{"context_request":{"search":""}}',
        '{"context_request":[]}',
    ])
    def test_context_wire_contract_is_strict(self, raw: str) -> None:
        with pytest.raises(EngineeringError, match="Invalid context request"):
            ReportCodec(PayloadParser()).decode(raw)

    @pytest.mark.parametrize("supplied", [False, True])
    def test_review_citation_requires_delivered_page(self, tmp_path: Path, supplied: bool) -> None:
        root = tmp_path / "view"
        root.mkdir()
        (root / "report.py").write_text("class Report: pass")
        raw = json.dumps({
            "verdict": "reject", "findings": ["defect"],
            "solid": {"S": True, "O": True, "L": True, "I": True, "D": True},
            "polymorphism": True, "test_adequacy": True, "engineering_compliant": False,
            "evidence": {"S": "fixture"}, "claims": [
                {"finding": "defect", "criterion": "S", "kind": "semantic",
                 "subject": "Report", "path": "report.py", "locator": "0"}]})
        runner = ContextRunner(('{"context_request":{"path":"report.py","offset":0}}', raw)
                               if supplied else (raw,))
        assignment = Assignment(Role.REVIEWER, root, "task", tmp_path / "result.raw", "preflight")
        if supplied:
            result = self._agent(root, runner).execute(assignment)
            assert isinstance(result, Review) and result.claims[0].locator == "0"
        else:
            with pytest.raises(EngineeringError, match="page not supplied"):
                self._agent(root, runner).execute(assignment)

    def test_controller_owned_correction_returns_invalid_wire_submission_once(self, tmp_path: Path) -> None:
        root = tmp_path / "view"
        root.mkdir()
        runner = ContextRunner(("not JSON", '{"blocked":"unexpected retry"}'))
        assignment = Assignment(Role.TESTER, root, "task", tmp_path / "result.raw",
                                "test_design", controller_correction=True)
        result = self._agent(root, runner).execute(assignment)
        assert isinstance(result, RejectedReport)
        assert "strict JSON" in result.diagnostic
        assert len(runner.requests) == 1
        assert assignment.artifact.read_text() == "not JSON"
