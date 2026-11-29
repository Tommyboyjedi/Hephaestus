import ast
from pathlib import Path

import pytest

from hephaestus.data_classes.engineering.standards_request import StandardsRequest
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from hephaestus.validators.contract_inspection import ContractInspection
from hephaestus.validators.standards import Standards


class TestPackageInspector:
    @pytest.mark.parametrize(("path", "code", "rule"), [
        ("src/demo/service.py", "class Service: pass", "ENG-017"),
        ("src/demo/services/service.py", "class Service: pass\nclass Other: pass", "ENG-018"),
        ("src/demo/services/wrong.py", "class Service: pass", "ENG-018"),
        ("src/demo/services/port.py", "class Port(Protocol): pass", "ENG-017"),
        ("src/demo/services/utils/service.py", "class Service: pass", "ENG-020"),
        ("src/demo/services/utils/__init__.py", "", "ENG-020"),
        ("src/demo/services/__init__.py", "from .service import Service", "ENG-018"),
        ("src/demo/controllers/controller.py",
         "from demo.services.service import Service\nclass Controller: pass", "ENG-019"),
        ("src/demo/controllers/controller.py",
         "from ..services.service import Service\nclass Controller: pass", "ENG-019"),
        ("src/demo/interfaces/port.py",
         "from demo.services.service import Service as Implementation\nclass Port(Protocol): pass",
         "ENG-019"),
        ("src/demo/controllers/controller.py",
         "from demo.interfaces import *\nclass Controller: pass", "ENG-019"),
        ("tests/test_service.py", "class TestService: pass", "ENG-021"),
    ])
    def test_invalid_layout(self, path: str, code: str, rule: str) -> None:
        errors = Composition().syntax().inspect_package(path, ast.parse(code))
        assert any(rule in error for error in errors)

    @pytest.mark.parametrize(("path", "code"), [
        ("src/demo/services/service.py", "class Service: pass"),
        ("src/demo/interfaces/port.py", "class Port(Protocol): pass"),
        ("src/demo/controllers/controller.py",
         "from demo.interfaces.port import Port\nclass Controller: pass"),
        ("src/demo/factories/factory.py",
         "from demo.services.service import Service\nclass Factory: pass"),
        ("src/demo/data_classes/reports/result.py", "@dataclass(frozen=True)\nclass Result: pass"),
        ("src/demo/data_classes/reports/response.py", "type Response = str | int"),
        ("src/demo/__init__.py", '"""Package."""'),
        ("tests/services/test_service.py", "class TestService: pass"),
    ])
    def test_valid_layout(self, path: str, code: str) -> None:
        assert Composition().syntax().inspect_package(path, ast.parse(code)) == ()

    def test_candidate_cannot_use_flat_module_even_with_exception(self, tmp_path: Path) -> None:
        path = tmp_path / "src/demo/value.py"
        path.parent.mkdir(parents=True)
        path.write_text("class Value: pass")
        request = StandardsRequest(tmp_path / "baseline", tmp_path, ("src/demo/value.py",),
                                   (), ("src/demo/value.py:Value",))
        with pytest.raises(EngineeringError, match="ENG-017"):
            Standards(Composition().syntax(), ContractInspection()).check(request)

    def test_new_tests_cannot_use_flat_module(self, tmp_path: Path) -> None:
        path = tmp_path / "tests/test_service.py"
        path.parent.mkdir()
        path.write_text("class TestService:\n    def test_value(self) -> None: pass\n")
        request = StandardsRequest(tmp_path / "baseline", tmp_path,
                                   ("tests/test_service.py",), (), ())
        with pytest.raises(EngineeringError, match="ENG-021"):
            Standards(Composition().syntax(), ContractInspection()).check_tests(request)

    def test_test_subdirectory_mirrors_source(self) -> None:
        syntax = Composition().syntax()
        path = "tests/services/formatting/test_lower.py"
        assert not syntax.inspect_mirror(path, ("src/demo/services/formatting/lower.py",))
        assert any("ENG-021" in item for item in syntax.inspect_mirror(
            path, ("src/demo/services/unrelated.py",)))

    def test_planned_source_directory_can_be_used_before_implementation(self, tmp_path: Path) -> None:
        name = "tests/services/formatting/test_lower.py"
        path = tmp_path / name
        path.parent.mkdir(parents=True)
        path.write_text("class TestLower:\n    def test_value(self) -> None: pass\n")
        standards = Standards(Composition().syntax(), ContractInspection())
        request = StandardsRequest(tmp_path / "baseline", tmp_path, (name,), (), (),
                                   ("src/demo/services/formatting/lower.py",))
        standards.check_tests(request)
        with pytest.raises(EngineeringError, match="ENG-021"):
            standards.check_tests(StandardsRequest(tmp_path / "baseline", tmp_path, (name,), (), ()))
