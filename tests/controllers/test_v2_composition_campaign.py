import json
from dataclasses import replace
from pathlib import Path

import pytest

from hephaestus.adapters.local_verifier import LocalVerifier
from hephaestus.adapters.subprocess_runner import SubprocessRunner
from hephaestus.data_classes.architecture.v2_composition_authority import V2CompositionAuthority
from hephaestus.data_classes.engineering.v2_campaign_request import V2CampaignRequest
from hephaestus.data_classes.engineering.v2_leaf_inputs import V2LeafInputs
from hephaestus.enums.v2_leaf_phase import V2LeafPhase
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from hephaestus.services.file_inventory import FileInventory
from tests.controllers.v2_campaign_fixture import V2CampaignFixture
from tests.controllers.v2_composition_campaign_reasoning import V2CompositionCampaignReasoning


class TestV2CompositionCampaign:
    def _request(self, tmp_path: Path) -> V2CampaignRequest:
        request = V2CampaignFixture().request(tmp_path)
        first, second = request.targets
        authority = V2CompositionAuthority("src/demo/interfaces/case_normalizer.py",
                                           "src/demo/services/title_normalizer.py")
        second = replace(second, composition=authority)
        policy = replace(request.policy, source=(*request.policy.source, *second.source_paths[1:]))
        return replace(request, policy=policy, targets=(first, second),
                       task=request.task + " Compose TitleFormatter with a new CaseNormalizer Protocol "
                                           "and constructor-injected TitleNormalizer service.")

    @pytest.mark.parametrize("mode", ["success", "retry", "refactor", "second_veto", "global_veto"])
    def test_composition_is_transactional_and_preserves_frozen_artifacts(self, tmp_path: Path, mode: str) -> None:
        request = self._request(tmp_path)
        provider = V2CompositionCampaignReasoning(mode, request.root)
        composition = Composition()
        result = composition.run_v2_campaign(request, V2LeafInputs(
            provider.reply, LocalVerifier(((), 60), SubprocessRunner())))
        assert result.accepted is (mode not in ("second_veto", "global_veto")), result.diagnostic
        first, second = result.packages
        assert first.state.phase == V2LeafPhase.VERIFIED
        assert second.state.baseline == first.state.candidate
        assert second.state.implementation_failures == int(mode == "retry")
        assert second.state.source_refactors == int(mode == "refactor")
        assert sum(call.kind == V2ReasoningKind.COMPOSITION_DESIGN for call in provider.calls) == 1
        directory = request.journal.root / "WP-002"
        design = json.loads(next(directory.glob("*-v2-compiled-design.json")).read_text())
        assert len(design["composition_files"]) == 2
        frozen = next(event.test_manifest for event in second.events if event.phase == V2LeafPhase.IMPLEMENTATION)
        assert all(event.test_manifest == frozen for event in second.events
                   if event.phase in (V2LeafPhase.GREEN, V2LeafPhase.SOURCE_COMPLIANCE,
                                      V2LeafPhase.RECHECK_GREEN, V2LeafPhase.FINAL_REVIEW))
        assert result.manifest == FileInventory().scan(request.root)
        if result.accepted:
            assert second.verified_behaviours == ("BH-002",)
            assert composition.audit(request.root) == ()
            for item in design["composition_files"]:
                assert (request.root / item["path"]).read_text() == item["content"]
            assert all(result.manifest.contains(path) for path in request.targets[1].source_paths)
            assert list(request.journal.root.glob("*-v2-accepted-manifest.json"))
        else:
            assert result.manifest == request.baseline
            assert not list(request.journal.root.glob("*-v2-accepted-manifest.json"))
        reviews = [call for call in provider.calls if call.kind == V2ReasoningKind.FINAL_REVIEW
                   and call.behaviour is not None and call.behaviour.id == "BH-002"]
        assert len(reviews) == 1
        assert "class CaseNormalizer(Protocol)" in dict(reviews[0].facts)["actual_composition"]
        assert "class TitleNormalizer:" in dict(reviews[0].facts)["actual_implementation"]

    @pytest.mark.parametrize("mode", ["invalid_design", "foreign_path"])
    def test_rejected_architect_design_restores_prior_delivery(self, tmp_path: Path, mode: str) -> None:
        request = self._request(tmp_path)
        provider = V2CompositionCampaignReasoning(mode, request.root)
        with pytest.raises(EngineeringError):
            Composition().run_v2_campaign(request, V2LeafInputs(
                provider.reply, LocalVerifier(((), 60), SubprocessRunner())))
        assert FileInventory().scan(request.root) == request.baseline
        assert list((request.journal.root / "WP-001").glob("*-v2-package-verification.json"))
        assert not list(request.journal.root.glob("*-v2-accepted-manifest.json"))
