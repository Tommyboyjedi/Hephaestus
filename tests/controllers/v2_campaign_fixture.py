from dataclasses import replace
from pathlib import Path

from hephaestus.data_classes.engineering.v2_campaign_request import V2CampaignRequest
from hephaestus.data_classes.engineering.v2_work_assignment import V2WorkAssignment
from hephaestus.data_classes.engineering.v2_work_target import V2WorkTarget
from hephaestus.factories.composition import Composition
from tests.services.v2_compiler_fixture import V2CompilerFixture


class V2CampaignFixture:
    def request(self, tmp_path: Path) -> V2CampaignRequest:
        tests = V2CompilerFixture().request(tmp_path)
        symbols = tests.symbols
        output = tmp_path / "campaign"
        output.mkdir()
        target = V2WorkTarget(symbols.approved_source_paths[0], tests.target)
        second = V2WorkTarget("src/demo/services/title_formatter.py", "tests/services/test_title_formatter.py")
        policy = replace(symbols.policy, source=(*symbols.policy.source, second.source_path),
                         tests=(*symbols.policy.tests, second.test_path))
        task = ("Add LowerFormatter implementing Formatter; uppercase Unicode becomes lowercase.\n\n"
                "Add TitleFormatter implementing Formatter; mixed case words become title case. "
                "Retain the original interfaces, registry entries and tests.")
        return V2CampaignRequest(symbols.root, Composition().journal_factory(output), policy,
            tests.baseline, task, "src/demo", symbols.import_root, (target, second),
            (V2WorkAssignment("BH-001", "WP-001"), V2WorkAssignment("BH-002", "WP-002")),
            tuple(item for item in symbols.declarations if item.path != target.source_path))
