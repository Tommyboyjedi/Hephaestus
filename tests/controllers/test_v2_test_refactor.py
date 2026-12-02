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
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from hephaestus.services.file_inventory import FileInventory
from tests.controllers.v2_test_refactor_reasoning import V2TestRefactorReasoning
from tests.services.v2_compiler_fixture import V2CompilerFixture


class TestV2TestRefactor:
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

    @pytest.mark.parametrize(("mode", "count", "terminal"), [
        ("success", 1, V2LeafPhase.VERIFIED),
        ("two_repairs", 2, V2LeafPhase.VERIFIED),
        ("no_progress", 0, V2LeafPhase.BLOCKED),
        ("red_change", 2, V2LeafPhase.BLOCKED),
    ])
    def test_compliance_repairs_repeat_red_and_oracle(self, tmp_path: Path, mode: str,
                                                    count: int, terminal: V2LeafPhase) -> None:
        request = self._request(tmp_path)
        provider = V2TestRefactorReasoning(mode, request.root)
        composition = Composition()
        result = composition.run_v2_leaf(request, V2LeafInputs(
            provider.reply, LocalVerifier(((), 60), SubprocessRunner())))
        assert result.state.phase == terminal, result.state.diagnostic
        assert result.state.test_refactors == count, result.state.diagnostic
        assert result.state.implementation_failures == 0
        assert composition.replay_v2_leaf(V2LeafReplayRequest(
            request.behaviour.id, request.baseline.fingerprint, result.events))[-1] == result.state
        assert sum(event.phase == V2LeafPhase.RECHECK_RED for event in result.events) == count
        assert sum(event.phase == V2LeafPhase.RECHECK_ORACLE for event in result.events) == (
            count - 1 if mode == "red_change" else count)
        if terminal == V2LeafPhase.VERIFIED:
            text = (request.root / request.test_path).read_text()
            assert "assert LowerFormatter().format(value) == 'über'" in text
            assert "assert _v2_find_spec(" in text
            assert "elif" not in text
            assert composition.audit(request.root) == ()
            assert sum(call.kind == V2ReasoningKind.IMPLEMENTATION for call in provider.calls) == 1
        else:
            assert FileInventory().scan(request.root) == request.baseline
            assert not any(call.kind == V2ReasoningKind.IMPLEMENTATION for call in provider.calls)

    @pytest.mark.parametrize(("mode", "message"), [
        ("assertion_change", "changed assertions"),
        ("foreign_method", "only selected method"),
    ])
    def test_repair_cannot_change_assertion_or_method_authority(self, tmp_path: Path, mode: str,
                                                               message: str) -> None:
        request = self._request(tmp_path)
        provider = V2TestRefactorReasoning(mode, request.root)
        with pytest.raises(EngineeringError, match=message):
            Composition().run_v2_leaf(request, V2LeafInputs(
                provider.reply, LocalVerifier(((), 60), SubprocessRunner())))
        assert FileInventory().scan(request.root) == request.baseline
        assert not any(call.kind == V2ReasoningKind.IMPLEMENTATION for call in provider.calls)
