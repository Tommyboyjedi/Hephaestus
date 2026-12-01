import shutil
from pathlib import Path

from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.architecture.v2_symbol_declaration import V2SymbolDeclaration
from hephaestus.data_classes.architecture.v2_symbol_request import V2SymbolRequest
from hephaestus.data_classes.engineering.v2_call_scenario import V2CallScenario
from hephaestus.data_classes.engineering.v2_logic_scenario import V2LogicScenario
from hephaestus.data_classes.engineering.v2_test_render_request import V2TestRenderRequest
from hephaestus.factories.composition import Composition
from hephaestus.services.file_inventory import FileInventory


class V2CompilerFixture:
    def request(self, tmp_path: Path) -> V2TestRenderRequest:
        example = Path(__file__).resolve().parents[2] / "examples/smoke"
        root = tmp_path / "candidate"
        shutil.copytree(example / "project", root)
        policy = Policy.load(example / "policy.toml")
        baseline = FileInventory().scan(root)
        symbols = V2SymbolRequest(root, policy, (
            V2SymbolDeclaration("src/demo/services/lower_formatter.py", "LowerFormatter", ("format",)),
            V2SymbolDeclaration("src/demo/services/report.py", "Report", ("render",)),
            V2SymbolDeclaration("src/demo/services/upper_formatter.py", "UpperFormatter", ("format",)),
        ), policy.source, ".", baseline)
        catalog = Composition().v2_symbols(symbols)
        lower, report, upper = tuple(next(symbol.id for symbol in catalog if symbol.name == name)
                                      for name in ("LowerFormatter", "Report", "UpperFormatter"))
        return V2TestRenderRequest(symbols, baseline, "BH-001", policy.tests[0], (
            V2CallScenario("Unicode lowercase", lower, "format", ("ÜBER",), "über"),
            V2LogicScenario("Report substitution", (lower, report, upper),
                            "assert Report(LowerFormatter()).render('HELLO') == 'hello'\n"
                            "assert Report(UpperFormatter()).render('hello') == 'HELLO'"),
        ))
