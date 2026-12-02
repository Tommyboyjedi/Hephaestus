from dataclasses import replace
from pathlib import Path

import pytest

from hephaestus.data_classes.architecture.v2_symbol_declaration import V2SymbolDeclaration
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from tests.services.v2_compiler_fixture import V2CompilerFixture


class TestV2SymbolCatalog:
    def test_existing_out_of_write_scope_is_verified_and_import_roots_are_explicit(self, tmp_path: Path) -> None:
        request = V2CompilerFixture().request(tmp_path).symbols
        catalog = Composition().v2_symbols(request)
        assert catalog == Composition().v2_symbols(replace(request, declarations=tuple(reversed(request.declarations))))
        assert sum(symbol.prospective for symbol in catalog) == 1
        report = next(symbol for symbol in catalog if symbol.name == "Report")
        assert report.path not in request.policy.source
        assert report.module == "src.demo.services.report"
        installed = Composition().v2_symbols(replace(request, import_root="src"))
        assert installed[0].module == catalog[0].module.removeprefix("src.")
        (request.root / report.path).write_text("class Report: pass\n")
        with pytest.raises(EngineeringError, match="verified source manifest"):
            Composition().v2_symbols(request)

    @pytest.mark.parametrize("defect", ["duplicate", "unapproved", "invalid_name", "wrong_root", "method"])
    def test_catalog_authority(self, tmp_path: Path, defect: str) -> None:
        request = V2CompilerFixture().request(tmp_path).symbols
        options = {
            "duplicate": replace(request, declarations=(*request.declarations, request.declarations[0])),
            "unapproved": replace(request, approved_source_paths=()),
            "invalid_name": replace(request, declarations=(replace(request.declarations[0], name="class"),)),
            "wrong_root": replace(request, import_root="different"),
            "method": replace(request, declarations=(V2SymbolDeclaration(
                "src/demo/services/report.py", "Report", ("missing",)),)),
        }
        with pytest.raises(EngineeringError):
            Composition().v2_symbols(options[defect])
