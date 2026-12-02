import json
import sys
from pathlib import Path

from hephaestus.adapters.local_verifier import LocalVerifier
from hephaestus.adapters.subprocess_runner import SubprocessRunner
from hephaestus.data_classes.verification.v2_test_expectation import V2TestExpectation
from hephaestus.data_classes.verification.v2_verification_request import V2VerificationRequest
from hephaestus.enums.v2_gate_outcome import V2GateOutcome
from hephaestus.enums.v2_leaf_phase import V2LeafPhase
from hephaestus.factories.composition import Composition
from hephaestus.services.file_inventory import FileInventory
from tests.services.v2_compiler_fixture import V2CompilerFixture


class TestV2Verification:
    def test_real_baseline_red_green_and_journal(self, tmp_path: Path) -> None:
        tests = V2CompilerFixture().request(tmp_path)
        root = tests.symbols.root
        output = tmp_path / "evidence"
        output.mkdir()
        composition = Composition()
        journal = composition.journal_factory(output)
        verifier = LocalVerifier(((), 60), SubprocessRunner())
        request = V2VerificationRequest(root, journal, (sys.executable, "-m", "pytest", "-q"))
        before = FileInventory().scan(root)
        baseline = composition.verify_v2_tests(request, verifier)
        assert baseline.code == 0 and not baseline.defects and len(baseline.cases) == 2
        assert FileInventory().scan(root) == before
        rendered = composition.compile_v2_tests(tests)
        assert rendered.file.content is not None
        (root / rendered.file.path).write_text(rendered.file.content)
        red_manifest = FileInventory().scan(root)
        red = composition.verify_v2_tests(request, verifier)
        expectation = V2TestExpectation(V2LeafPhase.RED, baseline, rendered.selectors, (1,))
        assert composition.assess_v2_tests(red, expectation).outcome == V2GateOutcome.PASS
        assert FileInventory().scan(root) == red_manifest
        evidence = json.loads((output / red.evidence).read_text())
        assert evidence["candidate"] == red_manifest.fingerprint
        assert evidence["assessment"]["code"] == 1
        (root / "src/demo/services/lower_formatter.py").write_text(
            "class LowerFormatter:\n    def format(self, value: str) -> str:\n        return value.lower()\n")
        green = composition.verify_v2_tests(request, verifier)
        expectation = V2TestExpectation(V2LeafPhase.GREEN, baseline, rendered.selectors, (1,))
        assert composition.assess_v2_tests(green, expectation).outcome == V2GateOutcome.PASS
        assert len(green.cases) == 4 and len(list(output.glob("*-v2-pytest.json"))) == 3
        assert not list(output.glob("v2-verification-*"))
