import json
from dataclasses import replace
from datetime import datetime
from pathlib import Path

import pytest

from hephaestus.adapters.subprocess_runner import SubprocessRunner
from hephaestus.adapters.v2_pi_transport import V2PiTransport
from hephaestus.adapters.v2_reasoning_codec import V2ReasoningCodec
from hephaestus.adapters.v2_reasoning_gateway import V2ReasoningGateway
from hephaestus.adapters.v2_requirement_codec import V2RequirementCodec
from hephaestus.adapters.v2_wire_reader import V2WireReader
from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.data_classes.engineering.v2_pi_services import V2PiServices
from hephaestus.data_classes.engineering.v2_reasoning_settings import V2ReasoningSettings
from hephaestus.data_classes.engineering.v2_specification_decision import V2SpecificationDecision
from hephaestus.data_classes.engineering.v2_wire_reply import V2WireReply
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from hephaestus.services.v2_pi_prompt import V2PiPrompt
from hephaestus.validators.provider_extension import ProviderExtension
from tests.adapters.v2_pi_fixture import V2PiFixture
from tests.controllers.v2_campaign_reasoning import V2CampaignReasoning


class TestV2PiTransport:
    @pytest.mark.parametrize("kind", list(V2ReasoningKind))
    def test_role_contract_example_decodes_without_extra_fields(self, kind: V2ReasoningKind) -> None:
        system = V2PiPrompt().system(kind, EngineeringLimits())
        example = system.split("Response shape: ", 1)[1]
        assert Composition().decode_v2_reasoning(V2WireReply(kind, example)) is not None

    def test_commission_exposes_configured_wire_and_subdivision_limits(self) -> None:
        limits = EngineeringLimits(review_chars=12345, file_bytes=6789, subdivision_max_children=4)
        prompt = V2PiPrompt().system(V2ReasoningKind.SUBDIVISION, limits)
        assert "between 2 and 4" in prompt
        assert "12345 UTF-8 bytes" in prompt
        assert "6789 UTF-8 bytes" in prompt

    @pytest.mark.parametrize(("mode", "message"), [
        ("failure", "process failed"), ("empty", "empty or oversized"),
        ("oversized", "empty or oversized"), ("timeout", "timed out"),
        ("malformed", "Invalid V2 reasoning JSON"),
    ])
    def test_real_process_failure_cannot_become_a_reasoning_decision(self, tmp_path: Path,
                                                                  mode: str, message: str) -> None:
        directory = tmp_path / "journal"
        directory.mkdir()
        journal = Composition().journal_factory(directory)
        settings = V2PiFixture().settings(journal, mode)
        provider = V2CampaignReasoning("success")
        pi = V2PiTransport(settings, V2PiServices(SubprocessRunner(), ProviderExtension(), V2PiPrompt()))
        gateway = V2ReasoningGateway(V2ReasoningCodec(V2WireReader(settings.limits), V2RequirementCodec(V2WireReader(settings.limits))),
            V2ReasoningSettings(provider.reply, journal, settings.limits, pi))
        with pytest.raises(EngineeringError, match=message):
            gateway.decide(V2Commission(V2ReasoningKind.SPECIFICATION, None, ()))
        assert not provider.calls
        records = sorted(directory.glob("*-v2-pi-metrics.json"))
        expected = 1 + (settings.limits.report_corrections if mode == "malformed" else 0)
        assert len(records) == expected
        metrics = json.loads(records[0].read_text())
        assert metrics["call"] == 1 and metrics["actual_model"] is None and metrics["tokens"] is None
        assert metrics["status"] == ("timeout" if mode == "timeout" else
            "process_returned" if mode == "malformed" else "execution_failed")
        assert len(list(directory.glob("*-v2-reply.json"))) == (expected if mode == "malformed" else 0)
        assert datetime.fromisoformat(metrics["started_at_utc"]) <= datetime.fromisoformat(
            metrics["finished_at_utc"])
        assert metrics["elapsed_seconds"] >= 0

    @pytest.mark.parametrize("mode", ["unconfirmed", "foreign_provider", "extension_tampered", "no_prefix", "budget"])
    def test_configuration_and_budget_fail_closed(self, tmp_path: Path, mode: str) -> None:
        directory = tmp_path / "journal"
        directory.mkdir()
        journal = Composition().journal_factory(directory)
        settings = V2PiFixture().settings(journal)
        if mode == "unconfirmed":
            settings = replace(settings, confirmed_shared_bridge=False)
        if mode == "foreign_provider":
            settings = replace(settings, config=replace(settings.config, provider="other"))
        if mode == "extension_tampered":
            Path(settings.config.provider_extension).write_text("modified")
        if mode == "no_prefix":
            settings = replace(settings, config=replace(settings.config, prefix=()))
        if mode == "budget":
            settings = replace(settings, config=replace(settings.config, total_calls=1))
        pi = V2PiTransport(settings, V2PiServices(SubprocessRunner(), ProviderExtension(), V2PiPrompt()))
        commission = V2Commission(V2ReasoningKind.SPECIFICATION, None, ())
        if mode == "budget":
            raw = pi.invoke(commission)
            assert isinstance(Composition().decode_v2_reasoning(
                V2WireReply(commission.kind, raw)), V2SpecificationDecision)
        with pytest.raises(EngineeringError):
            pi.invoke(commission)
        assert len(list(directory.glob("*-v2-pi-invocation.json"))) == int(mode == "budget")
