import hashlib
import json
from dataclasses import asdict, replace
from pathlib import Path

import pytest

from hephaestus.adapters.local_verifier import LocalVerifier
from hephaestus.adapters.subprocess_runner import SubprocessRunner
from hephaestus.data_classes.engineering.v2_leaf_inputs import V2LeafInputs
from hephaestus.factories.composition import Composition
from hephaestus.services.file_inventory import FileInventory
from tests.controllers.v2_campaign_fixture import V2CampaignFixture
from tests.controllers.v2_campaign_reasoning import V2CampaignReasoning


class TestV2NormalizationIntake:
    @pytest.mark.parametrize("mode", ["structural", "ruff", "broken_baseline"])
    def test_noncompliance_blocks_feature_reasoning_and_pins_evidence(self, tmp_path: Path, mode: str) -> None:
        request = V2CampaignFixture().request(tmp_path)
        path = request.root / "src/demo/services/upper_formatter.py"
        if mode == "ruff":
            body = "        unused = 1\n        return value.upper()\n"
        else:
            body = ("        if value == 'a':\n            return 'A'\n"
                    "        elif value == 'b':\n            return 'B'\n"
                    "        elif value == 'c':\n            return 'C'\n"
                    "        else:\n            return value.upper()\n")
        if mode == "broken_baseline":
            body = body.replace("value.upper()", "value.lower()")
        path.write_text("class UpperFormatter:\n    def format(self, value: str) -> str:\n" + body)
        inventory = FileInventory()
        request = replace(request, baseline=inventory.scan(request.root))
        provider = V2CampaignReasoning("success")
        result = Composition().run_v2_campaign(request, V2LeafInputs(
            provider.reply, LocalVerifier(((), 60), SubprocessRunner())))
        assert not result.accepted and not result.packages and not provider.calls
        assert result.manifest == request.baseline == inventory.scan(request.root)
        need = result.normalization
        assert need is not None
        assert need.candidate == request.baseline.fingerprint
        assert need.baseline_green is (mode != "broken_baseline")
        assert len(need.original_tests.cases) == 2
        assert need.original_tests.code == int(mode == "broken_baseline")
        expected = "ruff" if mode == "ruff" else "ENG-006"
        assert any(expected in finding for finding in need.assessment.findings)
        assert not list(request.journal.root.glob("*-v2-accepted-manifest.json"))
        assert not list(request.journal.root.glob("*-v2-campaign-plan.json"))
        record = next(request.journal.root.glob("*-v2-normalization-needed.json"))
        assert json.loads(record.read_text()) == json.loads(json.dumps(asdict(need)))
        names = (*need.assessment.evidence, need.original_tests.evidence)
        evidence = tuple((name, hashlib.sha256((request.journal.root / name).read_bytes()).hexdigest())
                         for name in names)
        payload = json.dumps((asdict(replace(need, approval_fingerprint="")), evidence),
                             sort_keys=True, ensure_ascii=False)
        assert need.approval_fingerprint == hashlib.sha256(payload.encode()).hexdigest()
        assert need.policy_digest == hashlib.sha256(json.dumps(
            asdict(request.policy), sort_keys=True, ensure_ascii=False).encode()).hexdigest()
