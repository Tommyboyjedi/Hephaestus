from dataclasses import replace
from pathlib import Path

import pytest

from hephaestus.data_classes.architecture.v2_binding_choice import V2BindingChoice
from hephaestus.data_classes.architecture.v2_design_request import V2DesignRequest
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from hephaestus.services.file_inventory import FileInventory
from tests.services.v2_compiler_fixture import V2CompilerFixture


class TestV2DesignIdentity:
    def _request(self, tmp_path: Path) -> V2DesignRequest:
        tests = V2CompilerFixture().request(tmp_path)
        symbols = tests.symbols
        return V2DesignRequest(symbols.root, symbols.policy, tests.baseline, "src/demo",
                               symbols.approved_source_paths, symbols.approved_source_paths[0],
                               V2BindingChoice("services.upper_formatter.UpperFormatter", "LowerFormatter"))

    @pytest.mark.parametrize(("root", "identity"), [
        (".", "src.demo.services.upper_formatter.UpperFormatter"),
        ("src", "demo.services.upper_formatter.UpperFormatter"),
        ("src/demo", "services.upper_formatter.UpperFormatter"),
    ])
    def test_exact_import_identity_resolves_to_existing_binding(self, tmp_path: Path, root: str,
                                                               identity: str) -> None:
        request = self._request(tmp_path)
        composition = Composition()
        expected = composition.compile_v2_design(request)
        actual = composition.compile_v2_design(replace(
            request, import_root=root, choice=replace(request.choice, existing_implementation=identity)))
        assert actual == expected
        assert FileInventory().scan(request.root) == request.manifest

    @pytest.mark.parametrize("identity", [
        "UpperFormatter", "demo.services.upper_formatter.UpperFormatter",
        "foreign.src.demo.services.upper_formatter.UpperFormatter",
    ])
    def test_approximate_identities_are_not_resolved(self, tmp_path: Path, identity: str) -> None:
        request = self._request(tmp_path)
        with pytest.raises(EngineeringError, match="registered implementation"):
            Composition().compile_v2_design(replace(
                request, import_root=".", choice=replace(request.choice, existing_implementation=identity)))
        assert FileInventory().scan(request.root) == request.manifest
