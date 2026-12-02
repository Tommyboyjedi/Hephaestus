import json
from pathlib import Path

import pytest

from hephaestus.adapters.local_verifier import LocalVerifier
from hephaestus.adapters.subprocess_runner import SubprocessRunner
from hephaestus.data_classes.engineering.v2_leaf_inputs import V2LeafInputs
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from hephaestus.services.file_inventory import FileInventory
from tests.controllers.v2_registry_adoption_fixture import V2RegistryAdoptionFixture
from tests.controllers.v2_registry_adoption_reasoning import V2RegistryAdoptionReasoning


class TestV2RegistryAdoption:
    @pytest.mark.parametrize("mode", ["success", "global_veto"])
    def test_registration_is_deterministic_and_preserves_every_source_byte(self, tmp_path: Path, mode: str) -> None:
        request = V2RegistryAdoptionFixture().request(tmp_path, mode)
        provider = V2RegistryAdoptionReasoning(mode, request.root)
        result = Composition().run_v2_campaign(request, V2LeafInputs(
            provider.reply, LocalVerifier(((), 60), SubprocessRunner())))
        assert result.accepted is (mode == "success"), result.diagnostic
        assert [call.kind for call in provider.calls[:2]] == [
            V2ReasoningKind.NORMALIZATION_REVIEW, V2ReasoningKind.SPECIFICATION]
        normalized = FileInventory().scan(request.journal.root / "normalized-baseline")
        changed = tuple(item.path for item in normalized.entries if item.digest != request.baseline.get(item.path))
        assert changed == ("architecture.json",)
        assert result.packages[0].state.baseline == normalized.fingerprint
        record = json.loads(next(request.journal.root.glob("*-v2-normalization-step.json")).read_text())
        assert record["written_path"] == "architecture.json" and not record["remaining_findings"]
        assert result.manifest == FileInventory().scan(request.root)
        if result.accepted:
            assert Composition().audit(request.root) == ()
        else:
            assert result.manifest == request.baseline

    @pytest.mark.parametrize(("mode", "message"), [
        ("incompatible", "signatures differ"),
        ("wrong_method", "signatures differ"),
        ("unknown_binding", "existing binding"),
        ("protected_registry", "exceeds approved authority"),
        ("normalization_veto", "review veto"),
    ])
    def test_adoption_cannot_bypass_authority_or_review(self, tmp_path: Path, mode: str, message: str) -> None:
        request = V2RegistryAdoptionFixture().request(tmp_path, mode)
        provider = V2RegistryAdoptionReasoning(mode, request.root)
        with pytest.raises(EngineeringError, match=message):
            Composition().run_v2_campaign(request, V2LeafInputs(
                provider.reply, LocalVerifier(((), 60), SubprocessRunner())))
        assert FileInventory().scan(request.root) == request.baseline
        assert not list(request.journal.root.glob("*-v2-normalized-baseline.json"))
        assert not list(request.journal.root.glob("*-v2-accepted-manifest.json"))
        assert [call.kind for call in provider.calls] == (
            [V2ReasoningKind.NORMALIZATION_REVIEW] if mode == "normalization_veto" else [])
