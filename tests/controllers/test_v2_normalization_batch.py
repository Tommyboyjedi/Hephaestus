import json
from dataclasses import replace
from pathlib import Path

import pytest

from hephaestus.adapters.local_verifier import LocalVerifier
from hephaestus.adapters.subprocess_runner import SubprocessRunner
from hephaestus.data_classes.engineering.v2_leaf_inputs import V2LeafInputs
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from hephaestus.services.file_inventory import FileInventory
from tests.controllers.v2_normalization_execution_fixture import V2NormalizationExecutionFixture
from tests.controllers.v2_normalization_execution_reasoning import (
    V2NormalizationExecutionReasoning,
)


class TestV2NormalizationBatch:
    @pytest.mark.parametrize("mode", ["success", "global_veto"])
    def test_one_approval_normalizes_two_registered_classes(self, tmp_path: Path, mode: str) -> None:
        request = V2NormalizationExecutionFixture().request(tmp_path, multiple=True)
        provider = V2NormalizationExecutionReasoning(mode, request.root)
        result = Composition().run_v2_campaign(request, V2LeafInputs(
            provider.reply, LocalVerifier(((), 60), SubprocessRunner())))
        assert result.accepted is (mode == "success"), result.diagnostic
        assert [call.kind for call in provider.calls[:4]] == [
            V2ReasoningKind.NORMALIZATION_REPAIR, V2ReasoningKind.NORMALIZATION_REPAIR,
            V2ReasoningKind.NORMALIZATION_REVIEW, V2ReasoningKind.SPECIFICATION]
        records = [json.loads(path.read_text()) for path in
                   sorted(request.journal.root.glob("*-v2-normalization-step.json"))]
        assert len(records) == 2
        assert records[0]["before"] == request.baseline.fingerprint
        assert records[0]["after"] == records[1]["before"]
        assert len(records[0]["remaining_findings"]) == 1
        assert not records[1]["remaining_findings"]
        normalized = FileInventory().scan(request.journal.root / "normalized-baseline")
        assert normalized.fingerprint == records[1]["after"]
        approval = request.normalization_approval
        assert approval is not None
        changed = tuple(item.path for item in normalized.entries if item.digest != request.baseline.get(item.path))
        assert set(changed) == {target.path for target in approval.targets}
        assert result.packages[0].state.baseline == normalized.fingerprint
        assert result.manifest == FileInventory().scan(request.root)
        if not result.accepted:
            assert result.manifest == request.baseline

    @pytest.mark.parametrize(("mode", "message", "steps"), [
        ("missing_target", "stale or outside", 0),
        ("duplicate_target", "stale or outside", 0),
        ("second_regression", "changed original test outcomes", 1),
        ("second_no_progress", "did not remove exactly", 1),
    ])
    def test_batch_is_all_or_nothing(self, tmp_path: Path, mode: str, message: str, steps: int) -> None:
        request = V2NormalizationExecutionFixture().request(tmp_path, multiple=True)
        approval = request.normalization_approval
        assert approval is not None
        if mode == "missing_target":
            request = replace(request, normalization_approval=replace(approval, additional_targets=()))
        if mode == "duplicate_target":
            request = replace(request, normalization_approval=replace(approval, additional_targets=(approval.target,)))
        provider = V2NormalizationExecutionReasoning(mode, request.root)
        with pytest.raises(EngineeringError, match=message):
            Composition().run_v2_campaign(request, V2LeafInputs(
                provider.reply, LocalVerifier(((), 60), SubprocessRunner())))
        assert FileInventory().scan(request.root) == request.baseline
        assert len(list(request.journal.root.glob("*-v2-normalization-step.json"))) == steps
        assert not list(request.journal.root.glob("*-v2-normalized-baseline.json"))
        assert not list(request.journal.root.glob("*-v2-accepted-manifest.json"))
        assert not any(call.kind == V2ReasoningKind.SPECIFICATION for call in provider.calls)
        assert len(provider.calls) == (2 if steps else 0)
