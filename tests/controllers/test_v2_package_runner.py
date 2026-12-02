import json
from pathlib import Path

import pytest

from hephaestus.adapters.local_verifier import LocalVerifier
from hephaestus.adapters.subprocess_runner import SubprocessRunner
from hephaestus.data_classes.engineering.v2_campaign_plan_request import V2CampaignPlanRequest
from hephaestus.data_classes.engineering.v2_leaf_inputs import V2LeafInputs
from hephaestus.data_classes.engineering.v2_leaf_request import V2LeafRequest
from hephaestus.data_classes.engineering.v2_specification_request import V2SpecificationRequest
from hephaestus.data_classes.engineering.v2_work_assignment import V2WorkAssignment
from hephaestus.data_classes.engineering.v2_work_target import V2WorkTarget
from hephaestus.enums.v2_leaf_phase import V2LeafPhase
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from hephaestus.services.file_inventory import FileInventory
from tests.controllers.v2_package_reasoning import V2PackageReasoning
from tests.controllers.v2_specification_fixture import V2SpecificationFixture
from tests.services.v2_compiler_fixture import V2CompilerFixture


class TestV2PackageRunner:
    def _request(self, tmp_path: Path) -> V2LeafRequest:
        tests = V2CompilerFixture().request(tmp_path)
        symbols = tests.symbols
        composition = Composition()
        specification_dir, package_dir = tmp_path / "specification", tmp_path / "package"
        specification_dir.mkdir()
        package_dir.mkdir()
        task = (Path(__file__).resolve().parents[2] / "examples/smoke/task.md").read_text()
        specification = composition.specify_v2(V2SpecificationRequest(
            task, composition.journal_factory(specification_dir)), V2SpecificationFixture().reply)
        target = V2WorkTarget(symbols.approved_source_paths[0], tests.target)
        assignments = tuple(V2WorkAssignment(item.behaviour.id, "WP-001") for item in specification.behaviours)
        package = composition.plan_v2_campaign(V2CampaignPlanRequest(
            specification, symbols.policy, (target,), assignments)).packages[0]
        behaviours = tuple(item.behaviour for item in package.behaviours)
        return V2LeafRequest(symbols.root, composition.journal_factory(package_dir), symbols.policy,
            tests.baseline, behaviours[0], "src/demo", symbols.import_root, target.source_path, target.test_path,
            tuple(item for item in symbols.declarations if item.path != target.source_path),
            related_behaviours=behaviours[1:])

    @pytest.mark.parametrize("mode", ["success", "repair", "final_veto", "tester_constructor", "tester_guard"])
    def test_shared_class_once_with_independent_behaviour_evidence(self, tmp_path: Path, mode: str) -> None:
        request = self._request(tmp_path)
        provider = V2PackageReasoning(mode)
        composition = Composition()
        result = composition.run_v2_leaf(request, V2LeafInputs(
            provider.reply, LocalVerifier(((), 60), SubprocessRunner())))
        assert sum(item.kind == V2ReasoningKind.DESIGN for item in provider.calls) == 1
        assert sum(item.kind == V2ReasoningKind.IMPLEMENTATION for item in provider.calls) == 1
        ids = ("BH-001", "BH-002", "BH-003")
        assert result.state.phase == (V2LeafPhase.BLOCKED if mode == "final_veto" else V2LeafPhase.VERIFIED), result.state.diagnostic
        assert result.verified_behaviours == (() if mode == "final_veto" else ids)
        final_reviews = [item for item in provider.calls if item.kind == V2ReasoningKind.FINAL_REVIEW]
        assert tuple(item.behaviour.id for item in final_reviews if item.behaviour is not None) == ids, result.state.diagnostic
        oracle = [item for item in provider.calls if item.kind == V2ReasoningKind.ORACLE]
        assert len(oracle) == (5 if mode == "repair" else 3)
        records = [json.loads(path.read_text()) for path in
                   request.journal.root.glob("*-v2-behaviour-verification.json")]
        for identifier in ids:
            assert any(row["behaviour"] == identifier and row["phase"] == "red"
                       and all(case["status"] == "failure" for case in row["cases"])
                       and row["cases"] for row in records)
            assert any(row["behaviour"] == identifier and row["phase"] == "green"
                       and all(case["status"] == "pass" for case in row["cases"])
                       and row["cases"] for row in records)
        if mode in ("tester_constructor", "tester_guard"):
            rejected = [json.loads(path.read_text()) for path in
                        request.journal.root.glob("*-v2-test-submission-rejected.json")]
            assert len(rejected) == 1 and not rejected[0]["exhausted"] and rejected[0]["behaviour"] == "BH-002"
            calls = [item for item in provider.calls if item.kind == V2ReasoningKind.TESTS]
            assert tuple(item.behaviour.id for item in calls if item.behaviour is not None) == (
                "BH-001", "BH-002", "BH-002", "BH-003")
            assert calls[1].facts == calls[2].facts
            assert "Test contract rejection:" in calls[2].correction
            groups = [json.loads(path.read_text()) for path in request.journal.root.glob("*-v2-behaviour-tests.json")]
            assert sum(item["behaviour"]["id"] == "BH-001" for item in groups) == 1
        if mode == "final_veto":
            assert FileInventory().scan(request.root) == request.baseline
        else:
            assert composition.audit(request.root) == ()
            source = (request.root / request.source_path).read_text()
            tests = (request.root / request.test_path).read_text()
            assert source.count("class LowerFormatter:") == 1
            assert tests.count("class TestLowerFormatter:") == 1
            assert all("def test_" + identifier.lower().replace("-", "_") in tests for identifier in ids)

    def test_changed_sibling_cannot_erase_binding_oracle_veto(self, tmp_path: Path) -> None:
        request = self._request(tmp_path)
        provider = V2PackageReasoning("unchanged_sibling")
        with pytest.raises(EngineeringError, match="unchanged vetoed behaviour"):
            Composition().run_v2_leaf(request, V2LeafInputs(
                provider.reply, LocalVerifier(((), 60), SubprocessRunner())))
        assert FileInventory().scan(request.root) == request.baseline
        assert not any(item.kind == V2ReasoningKind.IMPLEMENTATION for item in provider.calls)
        assert sum(item.kind == V2ReasoningKind.ORACLE for item in provider.calls) == 2

    def test_persistent_invalid_submission_restores_package(self, tmp_path: Path) -> None:
        request = self._request(tmp_path)
        provider = V2PackageReasoning("tester_persistent_guard")
        with pytest.raises(EngineeringError, match="Controller supplies"):
            Composition().run_v2_leaf(request, V2LeafInputs(
                provider.reply, LocalVerifier(((), 60), SubprocessRunner())))
        assert FileInventory().scan(request.root) == request.baseline
        records = [json.loads(path.read_text()) for path in
                   sorted(request.journal.root.glob("*-v2-test-submission-rejected.json"))]
        assert len(records) == 1 + request.policy.limits.report_corrections
        assert records[-1]["exhausted"] and len({item["candidate"] for item in records}) == 1
        assert not any(item.kind in (V2ReasoningKind.ORACLE, V2ReasoningKind.IMPLEMENTATION) for item in provider.calls)
