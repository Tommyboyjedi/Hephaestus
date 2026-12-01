import ast
from dataclasses import replace
from pathlib import Path

import pytest

from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.data_classes.reports.test_case import TestCase as LogicCase
from hephaestus.data_classes.reports.test_logic import TestLogic as FunctionalLogic
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.services.focused_tests import FocusedTests
from hephaestus.services.test_scaffold import TestScaffold
from tests.controllers.focused_request_fixture import FocusedRequestFixture


class TestTestScaffold:
    def test_controller_assembles_and_preserves_earlier_tests(self, tmp_path: Path) -> None:
        request = FocusedRequestFixture().request(tmp_path, EngineeringLimits())
        evidence = replace(request.evidence, phase="test_functional",
                           approved_source_paths=("src/demo/data_classes/next_value.py",))
        request = replace(request, evidence=evidence)
        before = request.workspace.current_manifest()
        logic = FunctionalLogic((
            LogicCase("missing implementation", "from demo.data_classes.next_value import NextValue\n"
                      "assert NextValue().value == 2"),
            LogicCase("multiline value", "value = 'a\\nb'\nassert value == 'a\\nb'"),
        ))
        proposal = TestScaffold().assemble(request, logic)
        assert request.workspace.current_manifest() == before
        file = proposal.files[0]
        assert file.path == "tests/data_classes/test_next_value.py" and file.content is not None
        assert "class TestNextValue:" in file.content
        assert "def test_bh_001(self) -> None:" in file.content
        assert "def test_bh_001_02(self) -> None:" in file.content
        assert "assert _hephaestus_path('src/demo/data_classes/next_value.py').is_file()" in file.content
        assert file.content.count("_hephaestus_path(") == 1
        assert proposal.trace[0].id == "BH-001"
        assert "::TestNextValue::test_bh_001_02" in proposal.trace[0].evidence
        assert len(FocusedTests().apply(request, proposal)) == 2
        previous = (request.root / file.path).read_bytes()
        assert request.evidence.specification is not None
        next_request = replace(request, evidence=replace(evidence,
            active_behaviour=request.evidence.specification.behaviours[1]))
        followup = TestScaffold().assemble(next_request,
            FunctionalLogic((LogicCase("new independent case", "assert True"),)))
        assert followup.files[0].content is not None
        assert followup.files[0].content.encode().startswith(previous)
        assert FocusedTests().apply(next_request, followup) == (
            file.path + "::TestNextValue::test_bh_002",)
        assert request.workspace.current_manifest().includes(before)

    @pytest.mark.parametrize("body", ["def helper():\n    pass\nassert True",
                                     "value = 1", "assert True\nbreak",
                                     "assert True\nreturn", "assert True\nclass TestOther:\n    pass"])
    def test_invalid_body_is_rejected_without_writes(self, tmp_path: Path, body: str) -> None:
        request = FocusedRequestFixture().request(tmp_path, EngineeringLimits())
        request = replace(request, evidence=replace(request.evidence, phase="test_functional",
            approved_source_paths=("src/demo/data_classes/next_value.py",)))
        before = request.workspace.current_manifest()
        with pytest.raises((EngineeringError, SyntaxError)):
            TestScaffold().assemble(request, FunctionalLogic((LogicCase("invalid", body),)))
        assert request.workspace.current_manifest() == before

    def test_ambiguous_or_original_target_fails_closed(self, tmp_path: Path) -> None:
        request = FocusedRequestFixture().request(tmp_path, EngineeringLimits())
        evidence = replace(request.evidence, phase="test_functional", approved_source_paths=(
            "src/demo/data_classes/next_value.py", "src/demo/data_classes/another.py"))
        request = replace(request, evidence=evidence)
        logic = FunctionalLogic((LogicCase("case", "assert True"),))
        before = request.workspace.current_manifest()
        with pytest.raises(EngineeringError, match="unambiguous"):
            TestScaffold().assemble(request, logic)
        policy = replace(request.policy, tests=("tests/data_classes/test_old.py",))
        with pytest.raises(EngineeringError, match="unambiguous"):
            TestScaffold().assemble(replace(request, policy=policy), logic)
        assert request.workspace.current_manifest() == before

    def test_multiline_literal_preserves_assertion_meaning(self, tmp_path: Path) -> None:
        request = FocusedRequestFixture().request(tmp_path, EngineeringLimits())
        request = replace(request, evidence=replace(request.evidence, phase="test_functional",
            approved_source_paths=("src/demo/data_classes/next_value.py",)))
        body = 'value = """a\nb"""\nassert value == "a\\nb"'
        proposal = TestScaffold().assemble(request, FunctionalLogic((LogicCase("literal", body),)))
        assert proposal.files[0].content is not None
        tree = ast.parse(proposal.files[0].content)
        cls = tree.body[0]
        assert isinstance(cls, ast.ClassDef)
        method = cls.body[0]
        assert isinstance(method, ast.FunctionDef)
        assert ast.dump(ast.Module(body=method.body, type_ignores=[])) == ast.dump(ast.parse(body))

    @pytest.mark.parametrize("body", [
        "import importlib.util\nspec = importlib.util.spec_from_file_location('x', 'x.py', loader=None)\nassert spec",
        "from importlib.util import module_from_spec as make\nassert make(None)",
        "assert __import__('os')",
    ])
    def test_dynamic_loading_rejected_before_application(self, tmp_path: Path, body: str) -> None:
        request = FocusedRequestFixture().request(tmp_path, EngineeringLimits())
        request = replace(request, evidence=replace(request.evidence, phase="test_functional",
            approved_source_paths=("src/demo/data_classes/next_value.py",)))
        before = request.workspace.current_manifest()
        proposal = TestScaffold().assemble(request, FunctionalLogic((LogicCase("loader", body),)))
        with pytest.raises(EngineeringError, match="Unsupported dynamic module loading"):
            FocusedTests().apply(request, proposal)
        assert request.workspace.current_manifest() == before
