import ast
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from hephaestus.data_classes.architecture.v2_binding_choice import V2BindingChoice
from hephaestus.data_classes.architecture.v2_design_request import V2DesignRequest
from hephaestus.data_classes.engineering.v2_implementation_request import V2ImplementationRequest
from hephaestus.data_classes.engineering.v2_method_logic import V2MethodLogic
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from hephaestus.services.file_inventory import FileInventory
from tests.services.v2_compiler_fixture import V2CompilerFixture


class TestV2ImplementationCompiler:
    def _request(self, tmp_path: Path) -> V2ImplementationRequest:
        tests = V2CompilerFixture().request(tmp_path)
        symbols = tests.symbols
        design = Composition().compile_v2_design(V2DesignRequest(
            symbols.root, symbols.policy, tests.baseline, "src/demo",
            symbols.approved_source_paths, symbols.approved_source_paths[0],
            V2BindingChoice("services.upper_formatter.UpperFormatter", "LowerFormatter")))
        return V2ImplementationRequest(design, (V2MethodLogic("format", "return value.lower()"),))

    def test_exact_method_logic_preserves_approved_signature(self, tmp_path: Path) -> None:
        request = self._request(tmp_path)
        result = Composition().compile_v2_implementation(request)
        assert result == Composition().compile_v2_implementation(request)
        assert result.path == request.design.symbol.path
        assert result.content is not None
        tree = ast.parse(result.content)
        cls = tree.body[0]
        assert isinstance(cls, ast.ClassDef)
        method = cls.body[0]
        assert isinstance(method, ast.FunctionDef)
        assert method.name == "format"
        assert ast.unparse(method.args) == "self, value: str"
        assert method.returns is not None and ast.unparse(method.returns) == "str"
        assert ast.unparse(method.body[0]) == "return value.lower()"

    @pytest.mark.parametrize("body", [
        "", "pass", "...", "import os\nreturn value", "def helper():\n    pass\nreturn value",
        "return eval(value)", "global value\nreturn value", "yield value", "return value\nbreak",
    ])
    def test_invalid_method_logic_fails_closed(self, tmp_path: Path, body: str) -> None:
        request = self._request(tmp_path)
        with pytest.raises((EngineeringError, SyntaxError)):
            Composition().compile_v2_implementation(replace(
                request, methods=(V2MethodLogic("format", body),)))

    @pytest.mark.parametrize("defect", ["missing", "unknown", "duplicate"])
    def test_method_set_is_controller_owned(self, tmp_path: Path, defect: str) -> None:
        request = self._request(tmp_path)
        choices = {
            "missing": (),
            "unknown": (V2MethodLogic("other", "return value"),),
            "duplicate": (*request.methods, *request.methods),
        }
        with pytest.raises(EngineeringError, match="exactly one body"):
            Composition().compile_v2_implementation(replace(request, methods=choices[defect]))

    def test_design_test_and_implementation_artifacts_work_together(self, tmp_path: Path) -> None:
        tests = V2CompilerFixture().request(tmp_path)
        symbols, compiler = tests.symbols, Composition()
        root = symbols.root
        design = compiler.compile_v2_design(V2DesignRequest(
            root, symbols.policy, tests.baseline, "src/demo", symbols.approved_source_paths,
            symbols.approved_source_paths[0],
            V2BindingChoice("services.upper_formatter.UpperFormatter", "LowerFormatter")))
        before = FileInventory().scan(root)
        rendered = compiler.compile_v2_tests(tests)
        assert rendered.file.content is not None and design.registry_change.content is not None
        assert FileInventory().scan(root) == before
        (root / rendered.file.path).write_text(rendered.file.content)
        (root / "architecture.json").write_text(design.registry_change.content)
        command = (sys.executable, "-m", "pytest", "-q")
        red = subprocess.run(command, check=False, cwd=root, capture_output=True, text=True, timeout=60)
        assert red.returncode == 1 and "2 failed, 2 passed" in red.stdout, red.stdout + red.stderr
        frozen = (root / rendered.file.path).read_bytes()
        implementation = compiler.compile_v2_implementation(V2ImplementationRequest(
            design, (V2MethodLogic("format", "return value.lower()"),)))
        assert implementation.content is not None
        (root / implementation.path).write_text(implementation.content)
        green = subprocess.run(command, check=False, cwd=root, capture_output=True, text=True, timeout=60)
        assert green.returncode == 0 and "4 passed" in green.stdout, green.stdout + green.stderr
        assert (root / rendered.file.path).read_bytes() == frozen
        assert compiler.audit(root) == ()
