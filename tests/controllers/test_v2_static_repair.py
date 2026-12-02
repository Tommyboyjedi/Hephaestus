import json
from pathlib import Path

import pytest

from hephaestus.adapters.local_verifier import LocalVerifier
from hephaestus.adapters.subprocess_runner import SubprocessRunner
from hephaestus.data_classes.engineering.v2_leaf_inputs import V2LeafInputs
from hephaestus.data_classes.engineering.v2_leaf_replay_request import V2LeafReplayRequest
from hephaestus.data_classes.engineering.v2_leaf_request import V2LeafRequest
from hephaestus.data_classes.reports.behaviour import Behaviour
from hephaestus.enums.v2_leaf_phase import V2LeafPhase
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from hephaestus.factories.composition import Composition
from hephaestus.services.file_inventory import FileInventory
from tests.controllers.v2_static_repair_reasoning import V2StaticRepairReasoning
from tests.services.v2_compiler_fixture import V2CompilerFixture


class TestV2StaticRepair:
    def _request(self, tmp_path: Path) -> V2LeafRequest:
        tests = V2CompilerFixture().request(tmp_path)
        symbols = tests.symbols
        output = tmp_path / "evidence"
        output.mkdir()
        return V2LeafRequest(symbols.root, Composition().journal_factory(output), symbols.policy,
            tests.baseline, Behaviour("BH-001", "Formatter", "Format uppercase text",
                                     "Return Unicode lowercase", "Add lowercase formatter"),
            "src/demo", symbols.import_root, symbols.approved_source_paths[0], tests.target,
            tuple(item for item in symbols.declarations if item.path != symbols.approved_source_paths[0]))

    @pytest.mark.parametrize(("mode", "source_repairs", "test_repairs", "accepted"), [
        ("ruff", 1, 0, True),
        ("mypy", 1, 0, True),
        ("both", 2, 0, True),
        ("test_ruff", 0, 1, True),
        ("new_finding", 0, 0, False),
        ("regression", 1, 0, False),
    ])
    def test_actual_static_findings_and_bounded_repair(self, tmp_path: Path, mode: str,
                                                     source_repairs: int, test_repairs: int,
                                                     accepted: bool) -> None:
        request = self._request(tmp_path)
        provider = V2StaticRepairReasoning(mode, request.root)
        composition = Composition()
        result = composition.run_v2_leaf(request, V2LeafInputs(
            provider.reply, LocalVerifier(((), 60), SubprocessRunner())))
        assert result.state.phase == (V2LeafPhase.VERIFIED if accepted else V2LeafPhase.BLOCKED), result.state.diagnostic
        assert result.state.source_refactors == source_repairs
        assert result.state.test_refactors == test_repairs, result.state.diagnostic
        assert result.state.implementation_failures == 0
        assert composition.replay_v2_leaf(V2LeafReplayRequest(
            request.behaviour.id, request.baseline.fingerprint, result.events))[-1] == result.state
        records = [json.loads(path.read_text()) for path in
                   request.journal.root.glob("*-v2-static-check.json")]
        assert any(row["result"]["code"] == 1 for row in records)
        repairs = [dict(call.facts)["selected_finding"] for call in provider.calls
                   if call.kind in (V2ReasoningKind.SOURCE_REFACTOR, V2ReasoningKind.TEST_REFACTOR)]
        expected = ["MYPY"] if mode == "mypy" else ["RUFF", "MYPY"] if mode == "both" else ["RUFF"]
        assert [finding.split()[0] for finding in repairs] == expected
        if accepted:
            assert composition.audit(request.root) == ()
            assert "unused" not in (request.root / request.source_path).read_text()
            assert "unused" not in (request.root / request.test_path).read_text()
        else:
            assert FileInventory().scan(request.root) == request.baseline
        assert not list(request.journal.root.glob("*accepted*"))
