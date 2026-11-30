import json
from pathlib import Path

import pytest

from hephaestus.factories.composition import Composition
from tests.controllers.fake_verifier import FakeVerifier
from tests.controllers.proposal_fault_agent import ProposalFaultAgent
from tests.controllers.traced_fixture_agent import TracedFixtureAgent
from tests.controllers.workflow_fixtures import WorkflowFixtures


class TestProposalFaults:
    @pytest.mark.parametrize("phase", ["design", "test_design", "implementation"])
    @pytest.mark.parametrize("persistent", [False, True])
    def test_unauthorized_proposal_is_discarded_before_same_role_retry(
            self, tmp_path: Path, phase: str, persistent: bool) -> None:
        agent = ProposalFaultAgent(phase, persistent)
        output = tmp_path / "run"
        repo = WorkflowFixtures.repository(tmp_path)
        before = (repo / "tests/data_classes/test_old.py").read_bytes()
        status = Composition().build_regression_workflow(TracedFixtureAgent(agent), FakeVerifier()).run(WorkflowFixtures.job(repo, output))
        assert status == ("blocked" if persistent else "accepted")
        assert agent.attempts == 2
        assert (output / "candidate/tests/data_classes/test_old.py").read_bytes() == before
        events = [json.loads(p.read_text()) for p in output.glob("*-role-failure.json")]
        assert len(events) == (2 if persistent else 1)
        assert all(item["kind"] == "authority" and item["phase"] == phase for item in events)
        starts = [json.loads(p.read_text()) for p in sorted(output.glob("*-role-start.json"))]
        index = next(i for i, item in enumerate(starts) if item["phase"] == phase)
        assert starts[index]["checkpoint"] == starts[index + 1]["checkpoint"]
        assert bool(list(output.glob("*-accepted-manifest.json"))) is not persistent
