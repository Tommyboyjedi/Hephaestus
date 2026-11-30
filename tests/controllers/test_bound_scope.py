import json
from dataclasses import replace
from pathlib import Path

import pytest

from hephaestus.factories.composition import Composition
from tests.controllers.bound_scope_agent import BoundScopeAgent
from tests.controllers.fake_verifier import FakeVerifier
from tests.controllers.traced_fixture_agent import TracedFixtureAgent
from tests.controllers.workflow_fixtures import WorkflowFixtures


class TestBoundScope:
    @pytest.mark.parametrize(("scope", "mode", "status", "attempts", "bound"), [
        (("src/demo/data_classes/value.py",), "omitted", "accepted", 1, True),
        (("src/demo/data_classes/value.py",), "explicit", "accepted", 1, False),
        (("src/demo/data_classes/value.py",), "empty", "blocked", 2, False),
        (("src/demo/data_classes/value.py",), "unauthorized", "blocked", 2, False),
        (("src/demo/data_classes/value.py",), "corrected", "accepted", 2, True),
        (("src/*",), "omitted", "blocked", 2, False),
        (("src/demo/data_classes/value.py", "src/other.py"), "omitted", "blocked", 2, False),
        (("tests/data_classes/test_value.py",), "omitted", "blocked", 2, False),
        (("architecture.json",), "omitted", "blocked", 2, False),
    ])
    def test_scope_is_bound_only_when_authority_leaves_no_choice(
            self, tmp_path: Path, scope: tuple[str, ...], mode: str,
            status: str, attempts: int, bound: bool) -> None:
        agent = BoundScopeAgent(mode)
        output = tmp_path / "run"
        repo = WorkflowFixtures.repository(tmp_path)
        job = WorkflowFixtures.job(repo, output)
        job = replace(job, policy=replace(job.policy, source=scope))
        assert Composition().build_regression_workflow(TracedFixtureAgent(agent), FakeVerifier()).run(job) == status
        assert agent.designs == attempts
        paths = list(output.glob("*-scope-bound.json"))
        assert bool(paths) is bound
        assert bool(list(output.glob("*-accepted-manifest.json"))) == (status == "accepted")
        if bound:
            assert json.loads(paths[0].read_text())["source_paths"] == list(scope)
            reports = [json.loads(p.read_text()) for p in output.glob("*-architect-output.json")]
            assert any(r["source_paths_omitted"] and not r["source_paths"] for r in reports)
            tester_input = json.loads(next(output.glob("*-tester-input.json")).read_text())
            assert tester_input["approved_source_paths"] == list(scope)
        if status == "blocked":
            assert not list(output.glob("*-tester-output.json"))
            assert not list(output.glob("*-developer-output.json"))
            assert (output / "candidate/src/demo/data_classes/value.py").read_bytes() == (
                repo / "src/demo/data_classes/value.py").read_bytes()
