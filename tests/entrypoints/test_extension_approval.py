import hashlib
from pathlib import Path

import pytest

from hephaestus.factories.composition import Composition
from tests.entrypoints.policy_fixtures import PolicyFixtures
from tests.entrypoints.stub_workflow import StubWorkflow


class TestExtensionApproval:
    @pytest.mark.parametrize("valid", [True, False])
    def test_rackai_requires_approved_external_entrypoint(self, tmp_path: Path,
                                                        monkeypatch: pytest.MonkeyPatch,
                                                        valid: bool) -> None:
        root = tmp_path / "job"
        root.mkdir()
        runtime = PolicyFixtures.invocation(root, monkeypatch)
        path = tmp_path / "rackai.ts"
        path.write_text("approved")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        text = runtime.read_text().replace('provider = "bridge"', 'provider = "rackai"')
        if valid:
            text += f'provider_extension = "{path}"\nprovider_extension_sha256 = "{digest}"\n'
        runtime.write_text(text)
        stub = StubWorkflow("accepted")
        monkeypatch.setattr(Composition, "compose", lambda *_: stub)
        assert Composition.main() == (0 if valid else 2)
        assert (stub.job is not None) == valid
