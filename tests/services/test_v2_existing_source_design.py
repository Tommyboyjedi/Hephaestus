from dataclasses import replace
from pathlib import Path

import pytest

from hephaestus.data_classes.architecture.v2_binding_choice import V2BindingChoice
from hephaestus.data_classes.architecture.v2_design_request import V2DesignRequest
from hephaestus.data_classes.architecture.v2_existing_source_authority import (
    V2ExistingSourceAuthority,
)
from hephaestus.data_classes.engineering.v2_artifact_request import V2ArtifactRequest
from hephaestus.data_classes.engineering.v2_implementation_request import V2ImplementationRequest
from hephaestus.data_classes.engineering.v2_leaf_request import V2LeafRequest
from hephaestus.data_classes.engineering.v2_method_logic import V2MethodLogic
from hephaestus.data_classes.reports.behaviour import Behaviour
from hephaestus.data_classes.reports.file_change import FileChange
from hephaestus.enums.v2_artifact_kind import V2ArtifactKind
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from hephaestus.services.file_inventory import FileInventory
from hephaestus.services.v2_artifact_writer import V2ArtifactWriter
from tests.services.v2_compiler_fixture import V2CompilerFixture


class TestV2ExistingSourceDesign:
    def _request(self, tmp_path: Path) -> V2DesignRequest:
        symbols = V2CompilerFixture().request(tmp_path).symbols
        path = "src/demo/services/upper_formatter.py"
        source = (symbols.root / path).read_text()
        (symbols.root / path).write_text("# original comment\n" + source +
            "\n    def unchanged(self) -> str:\n        return \"Untouched\"\n")
        return V2DesignRequest(symbols.root, replace(symbols.policy, source=(path,)),
            FileInventory().scan(symbols.root), "src/demo", (path,), path,
            V2BindingChoice("services.upper_formatter.UpperFormatter", "UpperFormatter"),
            existing=V2ExistingSourceAuthority("UpperFormatter", ("format",)))

    def test_compiler_preserves_every_byte_outside_approved_body(self, tmp_path: Path) -> None:
        request = self._request(tmp_path)
        composition = Composition()
        design = composition.compile_v2_design(request)
        change = composition.compile_v2_implementation(V2ImplementationRequest(
            design, (V2MethodLogic("format", "return value.strip().upper()"),)))
        original = (request.root / request.target).read_text()
        assert design.existing_source and not design.composition_files
        assert change.content == original.replace("value.upper()", "value.strip().upper()")
        assert FileInventory().scan(request.root) == request.manifest
        assert design.registry_change.content == (request.root / "architecture.json").read_text()

    @pytest.mark.parametrize("defect", ["protected", "unapproved", "wrong_class", "unknown_method", "duplicate", "stale"])
    def test_invalid_authority_rejected_without_writes(self, tmp_path: Path, defect: str) -> None:
        request = self._request(tmp_path)
        authority = request.existing
        assert authority is not None
        if defect == "stale":
            (request.root / request.target).write_text("class UpperFormatter: pass\n")
        options = {
            "protected": replace(request, policy=replace(request.policy, immutable=(request.target,))),
            "unapproved": replace(request, approved_source_paths=()),
            "wrong_class": replace(request, existing=replace(authority, class_name="Other")),
            "unknown_method": replace(request, existing=replace(authority, methods=("unknown",))),
            "duplicate": replace(request, existing=replace(authority, methods=("format", "format"))),
        }
        before = FileInventory().scan(request.root)
        with pytest.raises(EngineeringError):
            Composition().compile_v2_design(options.get(defect, request))
        assert FileInventory().scan(request.root) == before

    @pytest.mark.parametrize("defect", ["signature", "sibling", "comment", "registry"])
    def test_writer_independently_rejects_unauthorized_edits(self, tmp_path: Path, defect: str) -> None:
        request = self._request(tmp_path)
        journal = tmp_path / "evidence"
        journal.mkdir()
        leaf = V2LeafRequest(request.root, Composition().journal_factory(journal), request.policy,
            request.manifest, Behaviour("BH-001", "UpperFormatter", "Format", "Trim", "Trim"),
            request.package_root, ".", request.target, "tests/services/test_upper_formatter.py", (),
            existing=request.existing)
        source = (request.root / request.target).read_text()
        content = {"signature": source.replace("value: str", "value: object"),
                   "sibling": source.replace("Untouched", "Changed"),
                   "comment": source.replace("original comment", "changed comment"),
                   "registry": "{}"}[defect]
        kind = V2ArtifactKind.REGISTRY if defect == "registry" else V2ArtifactKind.SOURCE
        path = "architecture.json" if defect == "registry" else request.target
        with pytest.raises(EngineeringError):
            V2ArtifactWriter(FileInventory()).apply(V2ArtifactRequest(
                leaf, request.manifest, kind, replace_source=kind == V2ArtifactKind.SOURCE), FileChange(path, content))
        assert FileInventory().scan(request.root) == request.manifest
