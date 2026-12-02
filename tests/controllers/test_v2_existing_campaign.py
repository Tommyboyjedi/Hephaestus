import json
from dataclasses import replace
from pathlib import Path

import pytest

from hephaestus.adapters.local_verifier import LocalVerifier
from hephaestus.adapters.subprocess_runner import SubprocessRunner
from hephaestus.data_classes.architecture.v2_existing_source_authority import (
    V2ExistingSourceAuthority,
)
from hephaestus.data_classes.engineering.v2_campaign_request import V2CampaignRequest
from hephaestus.data_classes.engineering.v2_leaf_inputs import V2LeafInputs
from hephaestus.data_classes.engineering.v2_work_target import V2WorkTarget
from hephaestus.enums.v2_leaf_phase import V2LeafPhase
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from hephaestus.services.file_inventory import FileInventory
from tests.controllers.v2_campaign_fixture import V2CampaignFixture
from tests.controllers.v2_existing_campaign_reasoning import V2ExistingCampaignReasoning


class TestV2ExistingCampaign:
    def _request(self, tmp_path: Path) -> V2CampaignRequest:
        request = V2CampaignFixture().request(tmp_path)
        first = request.targets[0]
        second = V2WorkTarget("src/demo/services/upper_formatter.py", "tests/services/test_upper_formatter.py",
                              existing=V2ExistingSourceAuthority("UpperFormatter", ("format",)))
        policy = replace(request.policy, source=(first.source_path, second.source_path),
                         tests=(first.test_path, second.test_path))
        return replace(request, policy=policy, targets=(first, second),
            task="Add LowerFormatter implementing Formatter for Unicode lowercase.\n\n"
                 "Modify UpperFormatter.format to trim surrounding whitespace and uppercase. "
                 "Preserve existing architecture and original tests.")

    @pytest.mark.parametrize("mode", ["success", "retry", "refactor", "second_veto", "global_veto",
                                      "regression", "satisfied"])
    def test_existing_method_delivery_requires_real_red_and_preserves_prior_work(self, tmp_path: Path,
                                                                                  mode: str) -> None:
        request = self._request(tmp_path)
        provider = V2ExistingCampaignReasoning(mode, request.root)
        composition = Composition()
        result = composition.run_v2_campaign(request, V2LeafInputs(
            provider.reply, LocalVerifier(((), 60), SubprocessRunner())))
        assert result.accepted is (mode in ("success", "retry", "refactor")), result.diagnostic
        first, second = result.packages
        assert first.state.phase == V2LeafPhase.VERIFIED
        assert second.state.baseline == first.state.candidate
        assert second.state.implementation_failures == int(mode == "retry")
        assert second.state.source_refactors == int(mode == "refactor")
        assert sum(call.kind == V2ReasoningKind.DESIGN for call in provider.calls) == 1
        assert not any(call.kind == V2ReasoningKind.SUBDIVISION for call in provider.calls)
        directory = request.journal.root / "WP-002"
        design = json.loads(next(directory.glob("*-v2-compiled-design.json")).read_text())
        assert design["existing_source"]
        assert second.events[0].before == second.events[0].after
        assert result.manifest == FileInventory().scan(request.root)
        assert result.manifest.get("tests/services/test_report.py") == request.baseline.get("tests/services/test_report.py")
        if result.accepted:
            assert second.verified_behaviours == ("BH-002",)
            assert composition.audit(request.root) == ()
            target = request.targets[1]
            assert (request.root / target.source_path).read_text() == (
                "class UpperFormatter:\n    def format(self, value: str) -> str:\n        return value.strip().upper()\n")
            assert (request.root / "architecture.json").read_text() == design["registry_change"]["content"]
            assert list(request.journal.root.glob("*-v2-accepted-manifest.json"))
        else:
            expected = V2LeafPhase.VERIFIED if mode == "global_veto" else V2LeafPhase.BLOCKED
            assert second.state.phase == expected
            assert result.manifest == request.baseline
            assert not list(request.journal.root.glob("*-v2-accepted-manifest.json"))

    def test_unapproved_method_aborts_campaign_without_changes(self, tmp_path: Path) -> None:
        request = self._request(tmp_path)
        provider = V2ExistingCampaignReasoning("foreign_method", request.root)
        with pytest.raises(EngineeringError, match="approved existing method"):
            Composition().run_v2_campaign(request, V2LeafInputs(
                provider.reply, LocalVerifier(((), 60), SubprocessRunner())))
        assert FileInventory().scan(request.root) == request.baseline
        assert not list(request.journal.root.glob("*-v2-accepted-manifest.json"))
