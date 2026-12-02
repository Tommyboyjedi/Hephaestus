import json
from dataclasses import replace
from pathlib import Path

from hephaestus.adapters.local_verifier import LocalVerifier
from hephaestus.adapters.subprocess_runner import SubprocessRunner
from hephaestus.configuration.verification_requirements import VerificationRequirements
from hephaestus.data_classes.architecture.v2_existing_source_authority import (
    V2ExistingSourceAuthority,
)
from hephaestus.data_classes.architecture.v2_legacy_dependency_plan import V2LegacyDependencyPlan
from hephaestus.data_classes.engineering.v2_campaign_request import V2CampaignRequest
from hephaestus.data_classes.engineering.v2_leaf_inputs import V2LeafInputs
from hephaestus.data_classes.engineering.v2_normalization_approval import V2NormalizationApproval
from hephaestus.data_classes.engineering.v2_normalization_target import V2NormalizationTarget
from hephaestus.factories.composition import Composition
from hephaestus.services.file_inventory import FileInventory
from tests.controllers.v2_campaign_fixture import V2CampaignFixture
from tests.controllers.v2_campaign_reasoning import V2CampaignReasoning


class V2LegacyMigrationFixture:
    def request(self, tmp_path: Path, mode: str) -> V2CampaignRequest:
        request = V2CampaignFixture().request(tmp_path)
        implementation = "src/demo/services/upper_formatter.py"
        protocol = "src/demo/interfaces/formatter.py"
        consumer = "src/demo/services/report.py"
        (request.root / protocol).unlink()
        report = request.root / consumer
        source = report.read_text().replace("from src.demo.interfaces.formatter import Formatter",
            "from src.demo.services.upper_formatter import UpperFormatter").replace("formatter: Formatter",
            "formatter: UpperFormatter")
        if mode == "concrete_use":
            source = source.replace("return self._formatter.format(value)",
                "return value.upper() if isinstance(self._formatter, UpperFormatter) else self._formatter.format(value)")
        report.write_text(source)
        registry_path = request.root / "architecture.json"
        registry = json.loads(registry_path.read_text())
        registry["bindings"] = [item for item in registry["bindings"]
                                if item["implementation"] != "services.upper_formatter.UpperFormatter"]
        registry_path.write_text(json.dumps(registry, indent=2) + "\n")
        policy = replace(request.policy, source=(*request.policy.source, implementation, consumer, protocol))
        if mode == "protected_consumer":
            policy = replace(policy, immutable=(*policy.immutable, consumer))
        verifier = LocalVerifier(((), 60), SubprocessRunner())
        lint = VerificationRequirements().lint
        result = verifier.execute((*lint[:-1], "--no-cache", lint[-1]), request.root)
        assert result.code == 0, result.output
        request = replace(request, policy=policy, baseline=FileInventory().scan(request.root))
        provider = V2CampaignReasoning("success")
        result = Composition().run_v2_campaign(request, V2LeafInputs(provider.reply, verifier))
        need = result.normalization
        assert need is not None and need.baseline_green and not provider.calls
        primary = "Unregistered class: services.upper_formatter.UpperFormatter"
        secondary = "ENG-019 Concrete package dependency: src.demo.services.upper_formatter.UpperFormatter"
        assert set(need.assessment.findings) == {primary, secondary}, need.assessment.findings
        parameter = "unknown" if mode == "wrong_parameter" else "formatter"
        plan = V2LegacyDependencyPlan(protocol, "Formatter", consumer, "Report", parameter)
        methods = ("missing",) if mode == "wrong_method" else ("format",)
        extras = () if mode == "missing_finding" else (secondary,)
        target = V2NormalizationTarget(implementation, V2ExistingSourceAuthority("UpperFormatter", methods),
                                       primary, migration=plan, additional_findings=extras)
        approval = V2NormalizationApproval(need, request.journal.root, need.approval_fingerprint, target)
        journal = tmp_path / "approved"
        journal.mkdir()
        return replace(request, journal=Composition().journal_factory(journal), normalization_approval=approval)
