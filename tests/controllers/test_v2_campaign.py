import json
from pathlib import Path

import pytest

from hephaestus.adapters.local_verifier import LocalVerifier
from hephaestus.adapters.subprocess_runner import SubprocessRunner
from hephaestus.data_classes.engineering.v2_leaf_inputs import V2LeafInputs
from hephaestus.enums.v2_leaf_phase import V2LeafPhase
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from hephaestus.services.file_inventory import FileInventory
from tests.controllers.v2_campaign_fixture import V2CampaignFixture
from tests.controllers.v2_campaign_reasoning import V2CampaignReasoning


class TestV2Campaign:
    @pytest.mark.parametrize("mode", ["success", "second_veto", "global_veto", "obligation_missing",
                                      "obligation_foreign", "obligation_veto", "obligation_wrong_evidence",
                                      "obligation_duplicate"])
    def test_real_two_package_campaign_and_global_acceptance(self, tmp_path: Path, mode: str) -> None:
        request = V2CampaignFixture().request(tmp_path)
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
            closure = json.loads(next(request.journal.root.glob("*-v2-obligation-evidence.json")).read_text())
            assert record["closed_obligations"] == [item["id"] for item in closure["obligations"]]
            assert closure["candidate"] == record["fingerprint"]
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
            assert "original_registry" in facts["architecture_evidence"]
            assert "test_report.py" in facts["preservation_evidence"]
            assert "v2-behaviour-verification.json" in facts["verification_evidence"]

    def test_stale_candidate_cannot_be_accepted(self, tmp_path: Path) -> None:
        request = V2CampaignFixture().request(tmp_path)
        provider = V2CampaignReasoning("success")
        (request.root / "stale.txt").write_text("stale")
        with pytest.raises(EngineeringError, match="pinned disposable"):
            Composition().run_v2_campaign(request, V2LeafInputs(
                provider.reply, LocalVerifier(((), 60), SubprocessRunner())))
        assert not provider.calls
        assert not list(request.journal.root.glob("*accepted*"))
