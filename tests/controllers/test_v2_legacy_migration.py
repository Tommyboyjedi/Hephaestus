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
from tests.controllers.v2_legacy_migration_fixture import V2LegacyMigrationFixture
from tests.controllers.v2_legacy_migration_reasoning import V2LegacyMigrationReasoning


class TestV2LegacyMigration:
    @pytest.mark.parametrize("mode", ["success", "global_veto"])
    def test_extract_protocol_and_migrate_consumer_in_one_transaction(self, tmp_path: Path, mode: str) -> None:
        request = V2LegacyMigrationFixture().request(tmp_path, mode)
        provider = V2LegacyMigrationReasoning(mode, request.root)
        result = Composition().run_v2_campaign(request, V2LeafInputs(
            provider.reply, LocalVerifier(((), 60), SubprocessRunner())))
        assert result.accepted is (mode == "success"), result.diagnostic
        assert [call.kind for call in provider.calls[:2]] == [
            V2ReasoningKind.NORMALIZATION_REVIEW, V2ReasoningKind.SPECIFICATION]
        normalized = FileInventory().scan(request.journal.root / "normalized-baseline")
        changed = {item.path for item in normalized.entries if item.digest != request.baseline.get(item.path)}
        assert changed == {"architecture.json", "src/demo/interfaces/formatter.py", "src/demo/services/report.py"}
        record = json.loads(next(request.journal.root.glob("*-v2-normalization-step.json")).read_text())
        assert set(record["written_paths"]) == changed and not record["remaining_findings"]
        assert result.packages[0].state.baseline == normalized.fingerprint
        assert result.manifest == FileInventory().scan(request.root)
        if result.accepted:
            assert Composition().audit(request.root) == ()
        else:
            assert result.manifest == request.baseline

    @pytest.mark.parametrize(("mode", "message"), [
        ("missing_finding", "stale or outside"),
        ("wrong_parameter", "concrete constructor annotation"),
        ("wrong_method", "ordered supported public methods"),
        ("protected_consumer", "exceeds approved artifact authority"),
        ("concrete_use", "concrete name has other uses"),
        ("normalization_veto", "review veto"),
    ])
    def test_invalid_migration_restores_original_candidate(self, tmp_path: Path, mode: str, message: str) -> None:
        request = V2LegacyMigrationFixture().request(tmp_path, mode)
        provider = V2LegacyMigrationReasoning(mode, request.root)
        with pytest.raises(EngineeringError, match=message):
            Composition().run_v2_campaign(request, V2LeafInputs(
                provider.reply, LocalVerifier(((), 60), SubprocessRunner())))
        assert FileInventory().scan(request.root) == request.baseline
        assert not list(request.journal.root.glob("*-v2-normalized-baseline.json"))
        assert not list(request.journal.root.glob("*-v2-accepted-manifest.json"))
        assert [call.kind for call in provider.calls] == (
            [V2ReasoningKind.NORMALIZATION_REVIEW] if mode == "normalization_veto" else [])
