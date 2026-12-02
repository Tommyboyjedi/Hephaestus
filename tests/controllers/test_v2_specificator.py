import hashlib
import json
from pathlib import Path

import pytest

from hephaestus.data_classes.engineering.v2_specification_request import V2SpecificationRequest
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from tests.controllers.v2_specification_fixture import V2SpecificationFixture


class TestV2Specificator:
    def _request(self, tmp_path: Path) -> V2SpecificationRequest:
        task = (Path(__file__).resolve().parents[2] / "examples/smoke/task.md").read_text()
        return V2SpecificationRequest(task, Composition().journal_factory(tmp_path))

    def test_exact_task_grounding_and_independent_review(self, tmp_path: Path) -> None:
        request = self._request(tmp_path)
        provider = V2SpecificationFixture()
        specification = Composition().specify_v2(request, provider.reply)
        assert specification.task_digest == hashlib.sha256(request.task.encode()).hexdigest()
        assert tuple(item.behaviour.id for item in specification.behaviours) == ("BH-001", "BH-002", "BH-003")
        assert all(request.task[span.start:span.end] == span.text for span in specification.spans)
        assert "".join("".join(span.text.split()) for span in specification.spans) == "".join(request.task.split())
        excerpt = specification.behaviours[0].behaviour.request_excerpt
        assert excerpt == "Return Python str.lower() for empty strings,\nUnicode and ordinary input."
        assert excerpt == next(span.text for span in specification.spans if span.id == "REQ-002.02")
        assert "find_spec" not in excerpt
        assert {item.kind.value for item in specification.constraints} == {"architecture", "verification", "preservation"}
        assert all(item.ground.excerpt in next(span.text for span in specification.spans
                   if span.id == item.ground.requirement) for item in specification.constraints)
        assert len({item.id for item in specification.constraints}) == len(specification.constraints)
        assert len(specification.spans) == 13
        assert specification.behaviours[2].requirements == ("REQ-002.09",)
        assert json.loads(dict(provider.calls[0].facts)["requirement_spans"]) == json.loads(
            next(tmp_path.glob("*-v2-requirement-catalog.json")).read_text())
        assert {span.id for span in specification.spans} == (
            set(specification.context) | {item.ground.requirement for item in specification.constraints}
            | {identifier for item in specification.behaviours for identifier in item.requirements})
        assert [item.kind for item in provider.calls] == [
            V2ReasoningKind.SPECIFICATION, V2ReasoningKind.SPECIFICATION_REVIEW]
        assert all(item.behaviour is None for item in provider.calls)
        review = dict(provider.calls[1].facts)
        assert review["original_task"] == request.task
        assert json.loads(review["grounded_specification"])["task_digest"] == specification.task_digest
        assert len(list(tmp_path.glob("*-v2-frozen-specification.json"))) == 1

    @pytest.mark.parametrize("count", [8, 9, 10, 30])
    def test_behaviour_count_is_not_an_arbitrary_contract_limit(self, tmp_path: Path, count: int) -> None:
        request = self._request(tmp_path)
        provider = V2SpecificationFixture(count=count)
        specification = Composition().specify_v2(request, provider.reply)
        assert len(specification.behaviours) == count
        assert len({item.behaviour.id for item in specification.behaviours}) == count
        assert len(provider.calls) == 2
        assert len(list(tmp_path.glob("*-v2-frozen-specification.json"))) == 1

    @pytest.mark.parametrize("mode", ["missing", "foreign", "duplicate", "overlap", "invented_id", "ungrounded", "veto",
                                      "foreign_quote", "obligation_duplicate", "ownership_overlap", "wrong_kind"])
    def test_bad_specification_never_freezes(self, tmp_path: Path, mode: str) -> None:
        request = self._request(tmp_path)
        provider = V2SpecificationFixture(mode)
        composition = Composition()
        with pytest.raises(EngineeringError):
            composition.specify_v2(request, provider.reply)
        assert not list(tmp_path.glob("*-v2-frozen-specification.json"))
        rejected = sorted(tmp_path.glob("*-v2-response-rejected.json"))
        if mode in ("invented_id", "wrong_kind"):
            expected = 1 + composition.limits.report_corrections
            assert len(rejected) == expected
            assert json.loads(rejected[-1].read_text())["exhausted"]
            assert [call.kind for call in provider.calls] == [V2ReasoningKind.SPECIFICATION] * expected
            assert all("Response contract rejection:" in call.correction for call in provider.calls[1:])
        else:
            assert not rejected
            semantic = sorted(tmp_path.glob("*-v2-specification-rejected.json"))
            if mode == "veto":
                assert not semantic
                assert [call.kind for call in provider.calls] == [
                    V2ReasoningKind.SPECIFICATION, V2ReasoningKind.SPECIFICATION_REVIEW]
            else:
                expected_count = 1 + composition.limits.report_corrections
                assert len(semantic) == expected_count
                assert json.loads(semantic[-1].read_text())["exhausted"]
                assert [call.kind for call in provider.calls] == [V2ReasoningKind.SPECIFICATION] * expected_count

    def test_blank_task_cannot_be_commissioned(self, tmp_path: Path) -> None:
        provider = V2SpecificationFixture()
        request = V2SpecificationRequest(" \n\t", Composition().journal_factory(tmp_path))
        with pytest.raises(EngineeringError, match="nonempty"):
            Composition().specify_v2(request, provider.reply)
        assert not provider.calls
