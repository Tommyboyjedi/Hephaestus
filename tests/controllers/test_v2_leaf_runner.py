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
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from hephaestus.services.file_inventory import FileInventory
from tests.controllers.v2_scripted_reasoning import V2ScriptedReasoning
from tests.services.v2_compiler_fixture import V2CompilerFixture


class TestV2LeafRunner:
    def _request(self, tmp_path: Path) -> V2LeafRequest:
        tests = V2CompilerFixture().request(tmp_path)
        symbols = tests.symbols
        output = tmp_path / "evidence"
        output.mkdir()
        return V2LeafRequest(symbols.root, Composition().journal_factory(output), symbols.policy,
            tests.baseline, Behaviour("BH-001", "A formatter", "format Unicode uppercase",
                                     "Return Unicode lowercase", "Convert uppercase Unicode to lowercase"),
            "src/demo", symbols.import_root, symbols.approved_source_paths[0], tests.target,
            tuple(item for item in symbols.declarations if item.path != symbols.approved_source_paths[0]))

    @pytest.mark.parametrize(("mode", "terminal"), [
        ("success", V2LeafPhase.VERIFIED),
        ("oracle_repair", V2LeafPhase.VERIFIED),
        ("implementation_repair", V2LeafPhase.VERIFIED),
        ("oracle_exhaustion", V2LeafPhase.BLOCKED),
        ("implementation_exhaustion", V2LeafPhase.SUBDIVISION_REQUIRED),
        ("final_veto", V2LeafPhase.BLOCKED),
        ("refactor_success", V2LeafPhase.VERIFIED),
        ("refactor_two", V2LeafPhase.VERIFIED),
        ("refactor_no_progress", V2LeafPhase.BLOCKED),
        ("refactor_regression", V2LeafPhase.BLOCKED),
    ])
    def test_real_leaf_lifecycle(self, tmp_path: Path, mode: str, terminal: V2LeafPhase) -> None:
        request = self._request(tmp_path)
        provider = V2ScriptedReasoning(mode, request.root)
        inputs = V2LeafInputs(provider.reply, LocalVerifier(((), 60), SubprocessRunner()))
        composition = Composition()
        result = composition.run_v2_leaf(request, inputs)
        assert result.state.phase == terminal
        assert result.state.candidate == FileInventory().scan(request.root).fingerprint
        replay = composition.replay_v2_leaf(V2LeafReplayRequest(
            request.behaviour.id, request.baseline.fingerprint, result.events))
        assert replay[-1] == result.state
        assert len(list(request.journal.root.glob("*-v2-event.json"))) == len(result.events)
        for event in result.events:
            observation = json.loads((request.journal.root / event.evidence).read_text())
            assert observation["candidate"] == event.after
            assert observation["outcome"] == event.outcome.value
        assert not list(request.journal.root.glob("*accepted*"))
        if terminal == V2LeafPhase.VERIFIED:
            assert composition.audit(request.root) == ()
            assert "return value.lower()" in (request.root / request.source_path).read_text()
            assert "== 'über'" in (request.root / request.test_path).read_text()
            assert provider.calls[-1].kind == V2ReasoningKind.FINAL_REVIEW
        else:
            assert FileInventory().scan(request.root) == request.baseline
        if mode.startswith("oracle_"):
            assert sum(item.kind == V2ReasoningKind.TESTS for item in provider.calls) == 2
            assert any("Wrong expectation" in item.correction for item in provider.calls
                       if item.kind == V2ReasoningKind.TESTS)
        if mode.startswith("implementation_"):
            assert sum(item.kind == V2ReasoningKind.IMPLEMENTATION for item in provider.calls) == 2
            assert any("Behavioural assertion failures" in item.correction for item in provider.calls
                       if item.kind == V2ReasoningKind.IMPLEMENTATION)
        if mode.startswith("refactor_"):
            count = 2 if mode == "refactor_two" else 1
            assert sum(item.kind == V2ReasoningKind.SOURCE_REFACTOR for item in provider.calls) == count
            assert result.state.source_refactors == (0 if mode == "refactor_no_progress" else count)
            assert result.state.implementation_failures == 0
            assert sum(item.kind == V2ReasoningKind.IMPLEMENTATION for item in provider.calls) == 1
            repairs = [event for event in result.events if event.phase == V2LeafPhase.SOURCE_COMPLIANCE
                       and event.before != event.after]
            assert all(event.test_manifest == repairs[0].test_manifest for event in repairs)
            assert sum(event.phase == V2LeafPhase.RECHECK_GREEN for event in result.events) >= len(repairs)
        if mode == "oracle_exhaustion":
            assert not any(item.kind == V2ReasoningKind.IMPLEMENTATION for item in provider.calls)

    @pytest.mark.parametrize("mode", ["invalid_wire", "unchanged_veto", "mutation"])
    def test_unauthorized_or_unchanged_reasoning_aborts_and_restores(self, tmp_path: Path, mode: str) -> None:
        request = self._request(tmp_path)
        provider = V2ScriptedReasoning(mode, request.root)
        inputs = V2LeafInputs(provider.reply, LocalVerifier(((), 60), SubprocessRunner()))
        with pytest.raises(EngineeringError):
            Composition().run_v2_leaf(request, inputs)
        assert FileInventory().scan(request.root) == request.baseline
        assert list(request.journal.root.glob("*-v2-leaf-aborted.json"))
        assert not any(item.kind == V2ReasoningKind.IMPLEMENTATION for item in provider.calls)
        if mode == "unchanged_veto":
            assert sum(item.kind == V2ReasoningKind.ORACLE for item in provider.calls) == 1

    def test_stale_candidate_is_rejected_before_provider(self, tmp_path: Path) -> None:
        request = self._request(tmp_path)
        provider = V2ScriptedReasoning("success", request.root)
        (request.root / "untracked.txt").write_text("stale")
        inputs = V2LeafInputs(provider.reply, LocalVerifier(((), 60), SubprocessRunner()))
        with pytest.raises(EngineeringError, match="pinned disposable"):
            Composition().run_v2_leaf(request, inputs)
        assert not provider.calls
