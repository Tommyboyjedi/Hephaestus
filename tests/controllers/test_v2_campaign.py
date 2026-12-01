import json
from dataclasses import replace
from pathlib import Path

import pytest

from hephaestus.adapters.local_verifier import LocalVerifier
from hephaestus.adapters.subprocess_runner import SubprocessRunner
from hephaestus.data_classes.engineering.v2_campaign_request import V2CampaignRequest
from hephaestus.data_classes.engineering.v2_leaf_inputs import V2LeafInputs
from hephaestus.data_classes.engineering.v2_work_assignment import V2WorkAssignment
from hephaestus.data_classes.engineering.v2_work_target import V2WorkTarget
from hephaestus.enums.v2_leaf_phase import V2LeafPhase
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from hephaestus.services.file_inventory import FileInventory
from tests.controllers.v2_campaign_reasoning import V2CampaignReasoning
from tests.services.v2_compiler_fixture import V2CompilerFixture


class TestV2Campaign:
    def _request(self, tmp_path: Path) -> V2CampaignRequest:
        tests = V2CompilerFixture().request(tmp_path)
        symbols = tests.symbols
        output = tmp_path / "campaign"
        output.mkdir()
        target = V2WorkTarget(symbols.approved_source_paths[0], tests.target)
        second = V2WorkTarget("src/demo/services/title_formatter.py", "tests/services/test_title_formatter.py")
        policy = replace(symbols.policy, source=(*symbols.policy.source, second.source_path),
                         tests=(*symbols.policy.tests, second.test_path))
        task = ("Add LowerFormatter implementing Formatter; uppercase Unicode becomes lowercase.\n\n"
                "Add TitleFormatter implementing Formatter; mixed case words become title case. "
                "Retain the original interfaces, registry entries and tests.")
        return V2CampaignRequest(symbols.root, Composition().journal_factory(output), policy,
            tests.baseline, task, "src/demo", symbols.import_root, (target, second),
            (V2WorkAssignment("BH-001", "WP-001"), V2WorkAssignment("BH-002", "WP-002")),
            tuple(item for item in symbols.declarations if item.path != target.source_path))

    @pytest.mark.parametrize("mode", ["success", "second_veto", "global_veto"])
    def test_real_two_package_campaign_and_global_acceptance(self, tmp_path: Path, mode: str) -> None:
        request = self._request(tmp_path)
        provider = V2CampaignReasoning(mode)
        composition = Composition()
        result = composition.run_v2_campaign(request, V2LeafInputs(
            provider.reply, LocalVerifier(((), 60), SubprocessRunner())))
        assert result.accepted is (mode == "success")
        assert len(result.packages) == 2
        assert result.packages[0].state.phase == V2LeafPhase.VERIFIED
        assert result.packages[1].state.baseline == result.packages[0].state.candidate
        assert result.manifest == FileInventory().scan(request.root)
        accepted = list(request.journal.root.glob("*-v2-accepted-manifest.json"))
        reviews = [call for call in provider.calls if call.kind == V2ReasoningKind.CAMPAIGN_REVIEW]
        assert len(reviews) == (0 if mode == "second_veto" else 1)
        if mode == "success":
            assert len(accepted) == 1
            record = json.loads(accepted[0].read_text())
            assert record["fingerprint"] == result.manifest.fingerprint
            assert record["verified_behaviours"] == ["BH-001", "BH-002"]
            assert composition.audit(request.root) == ()
            for target in request.targets:
                assert result.manifest.contains(target.source_path)
                assert result.manifest.contains(target.test_path)
        else:
            assert not accepted
            assert result.manifest == request.baseline
        quality = [json.loads(path.read_text()) for path in
                   request.journal.root.glob("*-v2-integrated-quality.json")]
        assert all(row["result"]["code"] == 0 for row in quality)
        assert any("ruff" in row["command"] for row in quality)
        assert any("mypy" in row["command"] for row in quality)
        assert any("--cov-fail-under=90" in row["command"] for row in quality)
        assert any("gitleaks" in row["command"] for row in quality)
        second_runs = [json.loads(path.read_text()) for path in
                       (request.journal.root / "WP-002").glob("*-v2-pytest.json")]
        assert second_runs and all(any("test_lower_formatter.py" in case["selector"]
                                    and case["status"] == "pass" for case in row["assessment"]["cases"])
                                   for row in second_runs)
        if reviews:
            facts = dict(reviews[0].facts)
            assert facts["original_task"] == request.task
            assert "title_formatter.py" in facts["changed_artifacts"]
            assert "--cov-fail-under=90" in facts["quality_evidence"]

    def test_stale_candidate_cannot_be_accepted(self, tmp_path: Path) -> None:
        request = self._request(tmp_path)
        provider = V2CampaignReasoning("success")
        (request.root / "stale.txt").write_text("stale")
        with pytest.raises(EngineeringError, match="pinned disposable"):
            Composition().run_v2_campaign(request, V2LeafInputs(
                provider.reply, LocalVerifier(((), 60), SubprocessRunner())))
        assert not provider.calls
        assert not list(request.journal.root.glob("*accepted*"))
