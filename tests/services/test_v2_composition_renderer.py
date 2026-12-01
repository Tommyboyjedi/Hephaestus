import ast
from dataclasses import replace
from pathlib import Path

import pytest

from hephaestus.adapters.local_verifier import LocalVerifier
from hephaestus.adapters.subprocess_runner import SubprocessRunner
from hephaestus.data_classes.architecture.v2_symbol_declaration import V2SymbolDeclaration
from hephaestus.data_classes.architecture.v2_symbol_request import V2SymbolRequest
from hephaestus.data_classes.engineering.v2_implementation_request import V2ImplementationRequest
from hephaestus.data_classes.engineering.v2_logic_scenario import V2LogicScenario
from hephaestus.data_classes.engineering.v2_method_logic import V2MethodLogic
from hephaestus.data_classes.engineering.v2_test_render_request import V2TestRenderRequest
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from hephaestus.services.file_inventory import FileInventory
from tests.services.v2_composition_fixture import V2CompositionFixture


class TestV2CompositionRenderer:
    def test_real_composition_red_green_and_structural_binding(self, tmp_path: Path) -> None:
        request = V2CompositionFixture().request(tmp_path)
        composition = Composition()
        result = composition.compile_v2_design(request)
        assert result == composition.compile_v2_design(request)
        assert FileInventory().scan(request.root) == request.manifest
        assert request.composition is not None
        protocol, consumer = result.composition_files
        assert protocol.path == request.composition.protocol_path and consumer.path == request.target
        assert protocol.content is not None and consumer.content is not None
        assert "class TextNormalizer(Protocol)" in protocol.content
        assert "def __init__(self, dependency: TextNormalizer)" in consumer.content
        assert "return self._dependency.normalize(value)" in consumer.content
        assert result.registry.bindings[-1].annotation_sites == (
            "services.lower_formatter.LowerFormatter.__init__.dependency",)
        assert result.registry.bindings[-1].receiver == "self._dependency"
        assert result.registry.bindings[-1].port == "interfaces.text_normalizer.TextNormalizer"
        assert result.symbol.methods == ("normalize",)
        implementation = composition.compile_v2_implementation(V2ImplementationRequest(
            result, (V2MethodLogic("normalize", "return value.lower()"),)))
        declarations = (result.symbol, V2SymbolDeclaration(request.target, "LowerFormatter", ("format",)),
                        V2SymbolDeclaration("src/demo/services/report.py", "Report", ("render",)))
        symbols = V2SymbolRequest(request.root, request.policy, declarations,
                                  request.approved_source_paths, ".", request.manifest)
        catalog = composition.v2_symbols(symbols)
        tests = composition.compile_v2_tests(V2TestRenderRequest(
            symbols, request.manifest, "BH-001", request.policy.tests[0], (
                V2LogicScenario("Dependency substitution", tuple(item.id for item in catalog),
                    "formatter = LowerFormatter(UnicodeNormalizer())\n"
                    "assert Report(formatter).render('ÜBER') == 'über'\n"
                    "assert formatter.format('') == ''\n"
                    "assert formatter.format('HELLO') == 'hello'"),
            )))
        assert tests.file.content is not None
        (request.root / tests.file.path).write_text(tests.file.content)
        verifier = LocalVerifier(((), 60), SubprocessRunner())
        red = verifier.execute(request.policy.red, request.root)
        assert red.code == 1 and "1 failed" in red.output and "AssertionError" in red.output, red.output
        frozen = (request.root / tests.file.path).read_bytes()
        for change in (result.registry_change, protocol, consumer, implementation):
            assert change.content is not None
            (request.root / change.path).write_text(change.content)
        assert composition.audit(request.root) == ()
        for command in composition.quality_commands(request.root)[:2]:
            quality = verifier.execute(command, request.root)
            assert quality.code == 0, quality.output
        green = verifier.execute(request.policy.red, request.root)
        assert green.code == 0 and "3 passed" in green.output, green.output
        assert (request.root / tests.file.path).read_bytes() == frozen
        tree = ast.parse(consumer.content)
        assert not any(isinstance(node, ast.Name) and node.id == "UnicodeNormalizer" for node in ast.walk(tree))

    @pytest.mark.parametrize("defect", ["unapproved", "protected", "existing", "wrong_module",
                                        "collision", "private_method", "duplicate_method", "no_method", "import_root"])
    def test_composition_requires_explicit_paths_and_typed_identity(self, tmp_path: Path, defect: str) -> None:
        request = V2CompositionFixture().request(tmp_path)
        plan = request.composition
        assert plan is not None
        options = {
            "unapproved": replace(request, approved_source_paths=(request.target, plan.protocol_path)),
            "protected": replace(request, policy=replace(request.policy, immutable=(plan.protocol_path,))),
            "wrong_module": replace(request, composition=replace(plan, intent=replace(plan.intent, protocol_name="Other"))),
            "collision": replace(request, composition=replace(plan, intent=replace(plan.intent, implementation_name="LowerFormatter"),
                                    implementation_path=request.target)),
            "private_method": replace(request, composition=replace(plan, intent=replace(plan.intent, method_names=("_normalize",)))),
            "duplicate_method": replace(request, composition=replace(plan, intent=replace(plan.intent, method_names=("normalize", "normalize")))),
            "no_method": replace(request, composition=replace(plan, intent=replace(plan.intent, method_names=()))),
            "import_root": replace(request, composition=replace(plan, import_root="src/demo/interfaces")),
        }
        if defect == "existing":
            (request.root / plan.implementation_path).write_text("class UnicodeNormalizer: pass\n")
        before = FileInventory().scan(request.root)
        with pytest.raises(EngineeringError):
            Composition().compile_v2_design(options.get(defect, request))
        assert FileInventory().scan(request.root) == before
