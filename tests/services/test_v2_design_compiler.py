import json
from dataclasses import replace
from pathlib import Path

import pytest

from hephaestus.data_classes.architecture.v2_binding_choice import V2BindingChoice
from hephaestus.data_classes.architecture.v2_design_request import V2DesignRequest
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from hephaestus.services.file_inventory import FileInventory
from tests.services.v2_compiler_fixture import V2CompilerFixture


class TestV2DesignCompiler:
    def _request(self, tmp_path: Path) -> V2DesignRequest:
        tests = V2CompilerFixture().request(tmp_path)
        symbols = tests.symbols
        return V2DesignRequest(symbols.root, symbols.policy, tests.baseline, "src/demo",
                               symbols.approved_source_paths, symbols.approved_source_paths[0],
                               V2BindingChoice("services.upper_formatter.UpperFormatter", "LowerFormatter"))

    def test_existing_protocol_substitution_and_registry_preservation(self, tmp_path: Path) -> None:
        request = self._request(tmp_path)
        before = FileInventory().scan(request.root)
        compiler = Composition()
        result = compiler.compile_v2_design(request)
        assert result == compiler.compile_v2_design(request)
        assert FileInventory().scan(request.root) == before
        assert result.symbol.methods == ("format",)
        assert result.registry_change.content is not None
        original = json.loads((request.root / "architecture.json").read_text())
        updated = json.loads(result.registry_change.content)
        assert updated["exceptions"] == original["exceptions"]
        old_bindings = original["bindings"]
        assert all(all(new[key] == value for key, value in old.items())
                   for new, old in zip(updated["bindings"], old_bindings, strict=False))
        new_binding = updated["bindings"][-1]
        assert new_binding["implementation"] == "services.lower_formatter.LowerFormatter"
        assert new_binding["port"] == old_bindings[0]["port"]
        assert new_binding["consumer_module"] == old_bindings[0]["consumer_module"]
        assert new_binding["annotation_sites"] == old_bindings[0]["annotation_sites"]
        assert new_binding["receiver"] == old_bindings[0]["receiver"]
        assert result.deferred_scaffold.content == (
            "class LowerFormatter:\n    def format(self, value: str) -> str:\n        raise NotImplementedError\n")
        # Only the registry is applied before red. The class remains prospective.
        (request.root / "architecture.json").write_text(result.registry_change.content)
        assert not (request.root / request.target).exists()
        # Emulate the future implementation renderer filling the deferred method body.
        (request.root / request.target).write_text(
            result.deferred_scaffold.content.replace("raise NotImplementedError", "return value.lower()"))
        assert compiler.audit(request.root) == ()

    @pytest.mark.parametrize("defect", ["unknown_binding", "wrong_name", "outside", "unapproved", "package", "immutable"])
    def test_design_authority(self, tmp_path: Path, defect: str) -> None:
        request = self._request(tmp_path)
        choices = {
            "unknown_binding": replace(request, choice=replace(request.choice, existing_implementation="unknown")),
            "wrong_name": replace(request, choice=replace(request.choice, class_name="Other")),
            "outside": replace(request, target="../lower_formatter.py"),
            "unapproved": replace(request, approved_source_paths=()),
            "package": replace(request, package_root="src"),
            "immutable": replace(request, policy=replace(request.policy, immutable=("architecture.json",))),
        }
        before = FileInventory().scan(request.root)
        with pytest.raises(EngineeringError):
            Composition().compile_v2_design(choices[defect])
        assert FileInventory().scan(request.root) == before

    @pytest.mark.parametrize("path", ["architecture.json", "src/demo/interfaces/formatter.py", "src/demo/services/report.py"])
    def test_changed_verified_input_blocks(self, tmp_path: Path, path: str) -> None:
        request = self._request(tmp_path)
        target = request.root / path
        target.write_text(target.read_text() + "\n")
        with pytest.raises(EngineeringError, match="verified manifest"):
            Composition().compile_v2_design(request)

    def test_existing_target_blocks(self, tmp_path: Path) -> None:
        request = self._request(tmp_path)
        (request.root / request.target).write_text("class LowerFormatter: pass\n")
        with pytest.raises(EngineeringError, match="approved absent"):
            Composition().compile_v2_design(request)
