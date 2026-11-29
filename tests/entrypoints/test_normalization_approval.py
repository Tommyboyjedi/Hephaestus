import sys
from pathlib import Path

import pytest

from hephaestus.factories.composition import Composition
from tests.entrypoints.policy_fixtures import PolicyFixtures
from tests.entrypoints.stub_workflow import StubWorkflow


class TestNormalizationApproval:
    def test_cli_preapproval_reaches_work_request(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        PolicyFixtures.invocation(tmp_path, monkeypatch)
        monkeypatch.setattr(sys, "argv", [*sys.argv, "--approve-normalization"])
        stub = StubWorkflow("accepted")
        monkeypatch.setattr(Composition, "compose", lambda *_: stub)
        assert Composition.main() == 0
        assert stub.job is not None
        assert stub.job.normalization_approved is True
