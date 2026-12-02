import json
from dataclasses import replace
from pathlib import Path

import pytest

from hephaestus.adapters.local_verifier import LocalVerifier
from hephaestus.adapters.subprocess_runner import SubprocessRunner
from hephaestus.data_classes.engineering.v2_leaf_inputs import V2LeafInputs
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from hephaestus.services.file_inventory import FileInventory
from tests.adapters.v2_pi_fixture import V2PiFixture
from tests.controllers.v2_campaign_fixture import V2CampaignFixture
from tests.controllers.v2_campaign_reasoning import V2CampaignReasoning


class TestV2PiCampaign:
    @pytest.mark.parametrize("mode", ["success", "budget", "candidate_directory"])
    def test_real_subprocess_transport_is_shared_by_the_whole_campaign(self, tmp_path: Path, mode: str) -> None:
        request = V2CampaignFixture().request(tmp_path)
        settings = V2PiFixture().settings(request.journal)
        fallback = V2CampaignReasoning("success")
        if mode == "budget":
            settings = replace(settings, config=replace(settings.config, total_calls=8))
        if mode == "candidate_directory":
            settings = replace(settings, working_directory=request.root)
        inputs = V2LeafInputs(fallback.reply, LocalVerifier(((), 60), SubprocessRunner()), pi_settings=settings)
        if mode == "success":
            result = Composition().run_v2_campaign(request, inputs)
            assert result.accepted, result.diagnostic
            assert len(result.packages) == 2 and result.manifest == FileInventory().scan(request.root)
        else:
            message = "call budget exhausted" if mode == "budget" else "isolated working directory"
            with pytest.raises(EngineeringError, match=message):
                Composition().run_v2_campaign(request, inputs)
            assert FileInventory().scan(request.root) == request.baseline
        assert not fallback.calls
        records = [json.loads(path.read_text()) for path in request.journal.root.glob("*-v2-pi-metrics.json")]
        records.sort(key=lambda item: item["call"])
        expected = 13 if mode == "success" else 8 if mode == "budget" else 0
        assert [item["call"] for item in records] == list(range(1, expected + 1))
        assert all(item["status"] == "process_returned" for item in records)
        if mode == "budget":
            assert records[-1]["kind"] == "design"
        if mode == "success":
            assert records[-1]["kind"] == "campaign_review"
            assert len(list(request.journal.root.glob("*-v2-accepted-manifest.json"))) == 1
        else:
            assert not list(request.journal.root.glob("*-v2-accepted-manifest.json"))
