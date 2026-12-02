import ast
from pathlib import Path

import pytest

from hephaestus.adapters.local_verifier import LocalVerifier
from hephaestus.adapters.subprocess_runner import SubprocessRunner
from hephaestus.configuration.verification_requirements import VerificationRequirements
from hephaestus.controllers.v2_import_normalizer import V2ImportNormalizer
from hephaestus.data_classes.engineering.v2_artifact_request import V2ArtifactRequest
from hephaestus.data_classes.engineering.v2_import_normalization_request import (
    V2ImportNormalizationRequest,
)
from hephaestus.data_classes.engineering.v2_import_normalization_services import (
    V2ImportNormalizationServices,
)
from hephaestus.data_classes.engineering.v2_leaf_request import V2LeafRequest
from hephaestus.data_classes.reports.behaviour import Behaviour
from hephaestus.enums.v2_artifact_kind import V2ArtifactKind
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from hephaestus.services.file_inventory import FileInventory
from hephaestus.services.quality_plan import QualityPlan
from hephaestus.services.v2_artifact_writer import V2ArtifactWriter
from hephaestus.services.verification_view import VerificationView
from tests.controllers.v2_import_mutator import V2ImportMutator
from tests.services.v2_compiler_fixture import V2CompilerFixture


class TestV2ImportNormalizer:
    def _request(self, tmp_path: Path) -> V2ImportNormalizationRequest:
        tests = V2CompilerFixture().request(tmp_path)
        symbols = tests.symbols
        output = tmp_path / "evidence"
        output.mkdir()
        composition = Composition()
        leaf = V2LeafRequest(symbols.root, composition.journal_factory(output), symbols.policy,
            tests.baseline, Behaviour("BH-001", "Formatter", "Format", "Lowercase", "Add formatter"),
            "src/demo", symbols.import_root, symbols.approved_source_paths[0], tests.target,
            tuple(item for item in symbols.declarations if item.path != symbols.approved_source_paths[0]))
        return V2ImportNormalizationRequest(V2ArtifactRequest(leaf, tests.baseline, V2ArtifactKind.TEST),
                                            composition.compile_v2_tests(tests))

    def test_generated_multi_imports_pass_actual_ruff(self, tmp_path: Path) -> None:
        request = self._request(tmp_path)
        leaf = request.artifact.leaf
        inventory = FileInventory()
        verifier = LocalVerifier(((), 60), SubprocessRunner())
        requirements = VerificationRequirements()
        writer = V2ArtifactWriter(inventory)
        normalizer = V2ImportNormalizer(V2ImportNormalizationServices(
            inventory, writer, QualityPlan(requirements), verifier, VerificationView(inventory)))
        revised = normalizer.normalize(request)
        assert revised.selectors == request.rendered.selectors
        assert inventory.scan(leaf.root) == leaf.baseline
        assert revised.file.content is not None and request.rendered.file.content is not None
        before = ast.parse(request.rendered.file.content)
        after = ast.parse(revised.file.content)
        assert [ast.dump(node) for node in ast.walk(before) if isinstance(node, ast.Assert)] == [
            ast.dump(node) for node in ast.walk(after) if isinstance(node, ast.Assert)]
        writer.apply(request.artifact, revised.file)
        result = verifier.execute((*requirements.lint[:-1], "./" + leaf.test_path), leaf.root)
        assert result.code == 0, result.output
        assert list(leaf.journal.root.glob("*-v2-import-normalization.json"))
        # The prospective module must not change the import classification of frozen tests.
        frozen = (leaf.root / leaf.test_path).read_bytes()
        (leaf.root / leaf.source_path).write_text(
            "class LowerFormatter:\n    def format(self, value: str) -> str:\n        return value.lower()\n")
        result = verifier.execute(requirements.lint, leaf.root)
        assert result.code == 0, result.output
        assert (leaf.root / leaf.test_path).read_bytes() == frozen

    @pytest.mark.parametrize("defect", ["assertion", "foreign", "failed"])
    def test_rejects_non_import_mutations(self, tmp_path: Path, defect: str) -> None:
        request = self._request(tmp_path)
        leaf = request.artifact.leaf
        inventory = FileInventory()
        verifier = V2ImportMutator(leaf.test_path, defect)
        normalizer = V2ImportNormalizer(V2ImportNormalizationServices(
            inventory, V2ArtifactWriter(inventory), QualityPlan(VerificationRequirements()), verifier,
            VerificationView(inventory)))
        with pytest.raises(EngineeringError, match="V2 import normalization changed"):
            normalizer.normalize(request)
        assert inventory.scan(leaf.root) == leaf.baseline
