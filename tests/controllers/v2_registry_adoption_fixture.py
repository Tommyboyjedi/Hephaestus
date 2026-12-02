from dataclasses import replace
from pathlib import Path

from hephaestus.adapters.local_verifier import LocalVerifier
from hephaestus.adapters.subprocess_runner import SubprocessRunner
from hephaestus.configuration.verification_requirements import VerificationRequirements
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


class V2RegistryAdoptionFixture:
    def request(self, tmp_path: Path, mode: str) -> V2CampaignRequest:
        request = V2CampaignFixture().request(tmp_path)
        path = "src/demo/services/legacy_formatter.py"
        source = "class LegacyFormatter:\n    def format(self, value: str) -> str:\n        return value.upper()\n"
        if mode == "incompatible":
            source = source.replace("value: str", "value: object").replace("value.upper()", "str(value).upper()")
        (request.root / path).write_text(source)
        factory = request.root / "src/demo/factories/demo_factory.py"
        factory.write_text(factory.read_text().replace(
            "from src.demo.services.report import Report\nfrom src.demo.services.upper_formatter import UpperFormatter",
            "from src.demo.services.legacy_formatter import LegacyFormatter\nfrom src.demo.services.report import Report"
        ).replace("Report(UpperFormatter())", "Report(LegacyFormatter())"))
        verifier = LocalVerifier(((), 60), SubprocessRunner())
        lint = VerificationRequirements().lint
        result = verifier.execute((*lint[:-1], "--no-cache", lint[-1]), request.root)
        assert result.code == 0, result.output
        policy = replace(request.policy, source=(*request.policy.source, path))
        if mode == "protected_registry":
            policy = replace(policy, immutable=(*policy.immutable, "architecture.json"))
        request = replace(request, policy=policy, baseline=FileInventory().scan(request.root))
        provider = V2CampaignReasoning("success")
        result = Composition().run_v2_campaign(request, V2LeafInputs(
            provider.reply, verifier))
        need = result.normalization
        assert need is not None and need.baseline_green and not provider.calls
        assert need.assessment.findings == ("Unregistered class: services.legacy_formatter.LegacyFormatter",)
        binding = "services.upper_formatter.UpperFormatter" if mode != "unknown_binding" else "services.missing.Missing"
        methods = ("format",) if mode != "wrong_method" else ("other",)
        target = V2NormalizationTarget(path, V2ExistingSourceAuthority("LegacyFormatter", methods),
                                       need.assessment.findings[0], binding)
        approval = V2NormalizationApproval(need, request.journal.root, need.approval_fingerprint, target)
        journal = tmp_path / "approved"
        journal.mkdir()
        return replace(request, journal=Composition().journal_factory(journal), normalization_approval=approval)
