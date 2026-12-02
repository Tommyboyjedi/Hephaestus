from dataclasses import replace
from pathlib import Path

from hephaestus.data_classes.architecture.v2_binding_choice import V2BindingChoice
from hephaestus.data_classes.architecture.v2_composition_intent import V2CompositionIntent
from hephaestus.data_classes.architecture.v2_composition_plan import V2CompositionPlan
from hephaestus.data_classes.architecture.v2_design_request import V2DesignRequest
from tests.services.v2_compiler_fixture import V2CompilerFixture


class V2CompositionFixture:
    def request(self, tmp_path: Path) -> V2DesignRequest:
        symbols = V2CompilerFixture().request(tmp_path).symbols
        plan = V2CompositionPlan("src/demo/interfaces/text_normalizer.py",
            "src/demo/services/unicode_normalizer.py", ".",
            V2CompositionIntent("TextNormalizer", "UnicodeNormalizer", ("normalize",)))
        target = symbols.approved_source_paths[0]
        paths = (target, plan.protocol_path, plan.implementation_path)
        policy = replace(symbols.policy, source=paths)
        return V2DesignRequest(symbols.root, policy, symbols.source_manifest, "src/demo", paths, target,
            V2BindingChoice("services.upper_formatter.UpperFormatter", "LowerFormatter"), plan)
