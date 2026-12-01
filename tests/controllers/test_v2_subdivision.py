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
from tests.controllers.v2_subdivision_reasoning import V2SubdivisionReasoning


class TestV2Subdivision:
    @pytest.mark.parametrize("mode", ["success", "review_veto", "child_exhaustion"])
    def test_subdivision_requires_original_parent_and_child_closure(self, tmp_path: Path, mode: str) -> None:
        request = V2CampaignFixture().request(tmp_path)
        provider = V2SubdivisionReasoning(mode)
        composition = Composition()
        result = composition.run_v2_campaign(request, V2LeafInputs(
            provider.reply, LocalVerifier(((), 60), SubprocessRunner())))
        assert result.accepted is (mode == "success")
        assert len(result.packages) == 2
        assert result.packages[0].state.phase == V2LeafPhase.VERIFIED
        assert result.packages[1].state.baseline == result.packages[0].state.candidate
        assert sum(call.kind == V2ReasoningKind.SUBDIVISION for call in provider.calls) == 1
        assert sum(call.kind == V2ReasoningKind.SUBDIVISION_REVIEW for call in provider.calls) == 1
        original = request.journal.root / "WP-002"
        trigger = json.loads(next(original.glob("*-v2-subdivision-trigger.json")).read_text())
        seed = trigger["recovery_seed"]
        assert len(set(seed["failed_sources"])) == 2
        assert trigger["state"]["implementation_failures"] == 2
        assert trigger["state"]["candidate"] == result.packages[0].state.candidate
        accepted = list(request.journal.root.glob("*-v2-accepted-manifest.json"))
        if mode != "success":
            assert not accepted
            assert FileInventory().scan(request.root) == request.baseline
            assert not list(original.glob("*-v2-subdivision-closed.json"))
            return
        assert len(accepted) == 1
        record = json.loads(accepted[0].read_text())
        assert record["closed_root_behaviours"] == ["BH-001", "BH-002"]
        assert record["subdivision_children"] == ["BH-002.1", "BH-002.2"]
        assert result.packages[1].verified_behaviours == ("BH-002", "BH-002.1", "BH-002.2")
        assert (request.root / request.targets[1].test_path).read_text().startswith(seed["tests"]["file"]["content"])
        assert len(list(original.glob("*-v2-subdivision-closed.json"))) == 1
        assert sum(call.kind == V2ReasoningKind.DESIGN for call in provider.calls) == 2
        assert sum(call.kind == V2ReasoningKind.TESTS and call.behaviour is not None
                   and call.behaviour.id == "BH-002" for call in provider.calls) == 1
        retry = request.journal.root / "WP-002-subdivision"
        runs = [json.loads(path.read_text()) for path in retry.glob("*-v2-pytest.json")]
        assert runs and all(any("test_lower_formatter.py" in case["selector"] and case["status"] == "pass"
                                for case in row["assessment"]["cases"]) for row in runs)
        final_reviews = [json.loads(path.read_text()) for path in retry.glob("*-v2-behaviour-final-review.json")]
        assert {row["tests"]["behaviour"]["id"] for row in final_reviews} == {"BH-002", "BH-002.1", "BH-002.2"}
        assert composition.audit(request.root) == ()

    @pytest.mark.parametrize(("mode", "message"), [
        ("duplicate_parent", "duplicates parent"),
        ("foreign_requirement", "expands requirement scope"),
        ("repeated_source", "previously rejected source"),
    ])
    def test_unauthorized_subdivision_aborts_without_acceptance(self, tmp_path: Path, mode: str, message: str) -> None:
        request = V2CampaignFixture().request(tmp_path)
        provider = V2SubdivisionReasoning(mode)
        with pytest.raises(EngineeringError, match=message):
            Composition().run_v2_campaign(request, V2LeafInputs(
                provider.reply, LocalVerifier(((), 60), SubprocessRunner())))
        assert FileInventory().scan(request.root) == request.baseline
        assert not list(request.journal.root.glob("*-v2-accepted-manifest.json"))
        assert sum(call.kind == V2ReasoningKind.SUBDIVISION for call in provider.calls) == 1
