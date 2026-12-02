from dataclasses import replace
from pathlib import Path

from hephaestus.adapters.local_verifier import LocalVerifier
from hephaestus.adapters.subprocess_runner import SubprocessRunner
from hephaestus.data_classes.architecture.v2_existing_source_authority import (
    V2ExistingSourceAuthority,
)
from hephaestus.data_classes.engineering.v2_campaign_request import V2CampaignRequest
from hephaestus.data_classes.engineering.v2_leaf_inputs import V2LeafInputs
from hephaestus.data_classes.engineering.v2_normalization_approval import V2NormalizationApproval
from hephaestus.data_classes.engineering.v2_normalization_target import V2NormalizationTarget
from hephaestus.factories.composition import Composition
from hephaestus.services.file_inventory import FileInventory
from tests.controllers.v2_campaign_fixture import V2CampaignFixture
from tests.controllers.v2_campaign_reasoning import V2CampaignReasoning


class V2NormalizationExecutionFixture:
    def request(self, tmp_path: Path, multiple: bool = False) -> V2CampaignRequest:
        request = V2CampaignFixture().request(tmp_path)
        path = "src/demo/services/upper_formatter.py"
        (request.root / path).write_text(
            "class UpperFormatter:\n    def format(self, value: str) -> str:\n"
            "        if value == 'a':\n            return 'A'\n"
            "        elif value == 'b':\n            return 'B'\n"
            "        elif value == 'c':\n            return 'C'\n"
            "        else:\n            return value.upper()\n")
        report = "src/demo/services/report.py"
        if multiple:
            source = (request.root / report).read_text()
            (request.root / report).write_text(source.replace("        return self._formatter.format(value)\n",
                "        if value == 'a':\n            return self._formatter.format('a')\n"
                "        elif value == 'b':\n            return self._formatter.format('b')\n"
                "        elif value == 'c':\n            return self._formatter.format('c')\n"
                "        else:\n            return self._formatter.format(value)\n"))
        scope = (path, report) if multiple else (path,)
        request = replace(request, baseline=FileInventory().scan(request.root),
                          policy=replace(request.policy, source=(*request.policy.source, *scope)))
        provider = V2CampaignReasoning("success")
        result = Composition().run_v2_campaign(request, V2LeafInputs(
            provider.reply, LocalVerifier(((), 60), SubprocessRunner())))
        need = result.normalization
        assert need is not None and need.baseline_green and not provider.calls
        assert len(need.assessment.findings) == (2 if multiple else 1), need.assessment.findings
        first = next(item for item in need.assessment.findings if item.startswith("services.upper_formatter:"))
        additional = ()
        if multiple:
            finding = next(item for item in need.assessment.findings if item.startswith("services.report:"))
            additional = (V2NormalizationTarget(report, V2ExistingSourceAuthority("Report", ("render",)), finding),)
        approval = V2NormalizationApproval(need, request.journal.root, need.approval_fingerprint,
            V2NormalizationTarget(path, V2ExistingSourceAuthority("UpperFormatter", ("format",)), first),
            additional)
        journal = tmp_path / "approved"
        journal.mkdir()
        return replace(request, journal=Composition().journal_factory(journal), normalization_approval=approval)
