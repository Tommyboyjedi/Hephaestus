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


class TestV2NormalizationExecution:
    @pytest.mark.parametrize("mode", ["success", "global_veto"])
    def test_normalization_qualifies_baseline_before_feature_work(self, tmp_path: Path, mode: str) -> None:
        request = V2NormalizationExecutionFixture().request(tmp_path)
        provider = V2NormalizationExecutionReasoning(mode, request.root)
        result = Composition().run_v2_campaign(request, V2LeafInputs(
            provider.reply, LocalVerifier(((), 60), SubprocessRunner())))
        assert result.accepted is (mode == "success"), result.diagnostic
        kinds = [call.kind for call in provider.calls]
        assert kinds[:3] == [V2ReasoningKind.NORMALIZATION_REPAIR, V2ReasoningKind.NORMALIZATION_REVIEW,
                             V2ReasoningKind.SPECIFICATION]
        checkpoint = FileInventory().scan(request.journal.root / "normalized-baseline")
        assert checkpoint.fingerprint != request.baseline.fingerprint
        assert result.packages[0].state.baseline == checkpoint.fingerprint
        assert result.manifest == FileInventory().scan(request.root)
        assert result.manifest.get("tests/services/test_report.py") == request.baseline.get("tests/services/test_report.py")
        assert checkpoint.get("architecture.json") == request.baseline.get("architecture.json")
        assert list(request.journal.root.glob("*-v2-normalized-baseline.json"))
        accepted = list(request.journal.root.glob("*-v2-accepted-manifest.json"))
        if result.accepted:
            record = json.loads(accepted[0].read_text())
            assert record["original_baseline"] == request.baseline.fingerprint
            assert record["delivery_baseline"] == checkpoint.fingerprint
        else:
            assert not accepted and result.manifest == request.baseline

    @pytest.mark.parametrize(("mode", "message"), [
        ("fingerprint", "fingerprint mismatch"),
        ("tampered", "fingerprint mismatch"),
        ("stale_policy", "stale or outside"),
        ("foreign_method", "approved existing method"),
        ("regression", "changed original test outcomes"),
        ("noncompliant", "remains noncompliant"),
        ("normalization_veto", "review veto"),
    ])
    def test_failed_normalization_never_starts_features(self, tmp_path: Path, mode: str, message: str) -> None:
        request = V2NormalizationExecutionFixture().request(tmp_path)
        approval = request.normalization_approval
        assert approval is not None
        if mode == "fingerprint":
            request = replace(request, normalization_approval=replace(approval, fingerprint="0" * 64))
        if mode == "tampered":
            evidence = approval.evidence_root / approval.need.assessment.evidence[0]
            evidence.write_text(evidence.read_text() + "\n")
        if mode == "stale_policy":
            request = replace(request, policy=replace(request.policy, timeout=request.policy.timeout + 1))
        provider = V2NormalizationExecutionReasoning(mode, request.root)
        with pytest.raises(EngineeringError, match=message):
            Composition().run_v2_campaign(request, V2LeafInputs(
                provider.reply, LocalVerifier(((), 60), SubprocessRunner())))
        assert FileInventory().scan(request.root) == request.baseline
        assert not any(call.kind == V2ReasoningKind.SPECIFICATION for call in provider.calls)
        assert not list(request.journal.root.glob("*-v2-accepted-manifest.json"))
        assert not list(request.journal.root.glob("*-v2-normalized-baseline.json"))
        if mode in ("fingerprint", "tampered", "stale_policy"):
            assert not provider.calls
