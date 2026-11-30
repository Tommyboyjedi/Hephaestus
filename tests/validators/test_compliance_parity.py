import json
from pathlib import Path

from hephaestus.data_classes.architecture.contract import Contract
from hephaestus.factories.composition import Composition
from tests.validators.architecture_fixtures import ArchitectureFixtures


class TestComplianceParity:
    def test_self_repository_passes_target_gate(self) -> None:
        root = Path(__file__).resolve().parents[2]
        composition = Composition()
        assert composition.compliance().inspect(root) == composition.audit(root) == ()

    def test_typed_dependency_bundle_accepted_as_target_contract(self) -> None:
        root = Path(__file__).resolve().parents[2]
        contract = Contract("src/hephaestus/adapters/local_verifier.py", "LocalVerifier",
                            "src/hephaestus/interfaces/verification/verifier.py", "Verifier",
                            "src/hephaestus/controllers/verification_runner.py", "VerificationRunner")
        Composition().contracts().check(root, contract)

    def test_unchanged_unregistered_service_is_rejected(self, tmp_path: Path) -> None:
        root = ArchitectureFixtures.isolated(tmp_path)
        path = root / "src/hephaestus/services/rogue.py"
        path.write_text("class Rogue:\n    def run(self) -> None: pass\n")
        errors = Composition().compliance().inspect(root)
        assert any("Unregistered class: services.rogue.Rogue" in error for error in errors)

    def test_registry_cannot_hide_behavior_as_value(self, tmp_path: Path) -> None:
        root = ArchitectureFixtures.isolated(tmp_path)
        path = root / "architecture.json"
        registry = json.loads(path.read_text())
        binding = registry["bindings"].pop(0)
        registry["exceptions"].append({"name": binding["implementation"], "reason": "fake",
                                       "methods": ["__init__", "execute"]})
        path.write_text(json.dumps(registry))
        assert any("exception is stale" in error for error in Composition().compliance().inspect(root))

    def test_registry_is_required_for_existing_services(self, tmp_path: Path) -> None:
        root = ArchitectureFixtures.isolated(tmp_path)
        (root / "architecture.json").unlink()
        assert any("Unregistered class" in error for error in Composition().compliance().inspect(root))
