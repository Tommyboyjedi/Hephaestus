import json
from pathlib import Path

import pytest

from hephaestus.adapters.v2_reasoning_codec import V2ReasoningCodec
from hephaestus.adapters.v2_reasoning_gateway import V2ReasoningGateway
from hephaestus.adapters.v2_requirement_codec import V2RequirementCodec
from hephaestus.adapters.v2_wire_reader import V2WireReader
from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.data_classes.engineering.v2_reasoning_settings import V2ReasoningSettings
from hephaestus.data_classes.engineering.v2_wire_reply import V2WireReply
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from hephaestus.services.v2_pi_prompt import V2PiPrompt


class TestV2ReasoningCorrection:
    @pytest.mark.parametrize("kind", list(V2ReasoningKind))
    def test_wire_correction_keeps_original_authority(self, tmp_path: Path, kind: V2ReasoningKind) -> None:
        limits = EngineeringLimits()
        example = V2PiPrompt().system(kind, limits).split("Response shape: ", 1)[1]
        replies = iter(("{}", example))
        journal = Composition().journal_factory(tmp_path)
        codec = V2ReasoningCodec(V2WireReader(limits), V2RequirementCodec(V2WireReader(limits)))
        gateway = V2ReasoningGateway(codec, V2ReasoningSettings(lambda _: next(replies), journal, limits))
        commission = V2Commission(kind, None, (("authority", "original evidence"),), "prior feedback")
        decision = gateway.decide(commission)
        assert decision == codec.decode(V2WireReply(kind, example))
        requests = [json.loads(path.read_text()) for path in sorted(tmp_path.glob("*-v2-commission.json"))]
        assert len(requests) == 2
        assert {key: value for key, value in requests[0].items() if key != "correction"} == {
            key: value for key, value in requests[1].items() if key != "correction"}
        assert requests[1]["correction"].startswith("prior feedback\nResponse contract rejection:")
        rejected = json.loads(next(tmp_path.glob("*-v2-response-rejected.json")).read_text())
        assert not rejected["exhausted"]
        assert rejected["kind"] == kind.value
        assert len(list(tmp_path.glob("*-v2-reply.json"))) == 2

    @pytest.mark.parametrize("budget", [0, 1, 2])
    def test_exhaustion_uses_configured_budget(self, tmp_path: Path, budget: int) -> None:
        limits = EngineeringLimits(report_corrections=budget)
        journal = Composition().journal_factory(tmp_path)
        gateway = V2ReasoningGateway(V2ReasoningCodec(V2WireReader(limits), V2RequirementCodec(V2WireReader(limits))),
            V2ReasoningSettings(lambda _: "not JSON", journal, limits))
        with pytest.raises(EngineeringError, match="Invalid V2 reasoning JSON"):
            gateway.decide(V2Commission(V2ReasoningKind.DESIGN, None, ()))
        rejected = [json.loads(path.read_text()) for path in sorted(tmp_path.glob("*-v2-response-rejected.json"))]
        assert len(rejected) == budget + 1
        assert all(not item["exhausted"] for item in rejected[:-1])
        assert rejected[-1]["exhausted"]
        assert len(list(tmp_path.glob("*-v2-reply.json"))) == budget + 1

    def test_valid_independent_veto_is_never_recommissioned(self, tmp_path: Path) -> None:
        limits = EngineeringLimits()
        journal = Composition().journal_factory(tmp_path)
        reply = '{"complete":false,"faithful":true,"minimal":true,"reason":"Omitted requirement"}'
        codec = V2ReasoningCodec(V2WireReader(limits), V2RequirementCodec(V2WireReader(limits)))
        gateway = V2ReasoningGateway(codec, V2ReasoningSettings(lambda _: reply, journal, limits))
        commission = V2Commission(V2ReasoningKind.SPECIFICATION_REVIEW, None, ())
        assert gateway.decide(commission) == codec.decode(V2WireReply(commission.kind, reply))
        assert not list(tmp_path.glob("*-v2-response-rejected.json"))
        assert len(list(tmp_path.glob("*-v2-commission.json"))) == 1
