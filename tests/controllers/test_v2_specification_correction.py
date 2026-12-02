import json
from pathlib import Path

import pytest

from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.data_classes.engineering.v2_specification_request import V2SpecificationRequest
from hephaestus.enums.v2_reasoning_kind import V2ReasoningKind
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from tests.controllers.v2_specification_fixture import V2SpecificationFixture


class TestV2SpecificationCorrection:
    @pytest.mark.parametrize("budget", [0, 1, 2])
    def test_prose_context_requires_explicit_correction(self, tmp_path: Path, budget: int) -> None:
        composition = Composition(EngineeringLimits(report_corrections=budget))
        task = (Path(__file__).resolve().parents[2] / "examples/smoke/task.md").read_text()
        request = V2SpecificationRequest(task, composition.journal_factory(tmp_path))
        provider = V2SpecificationFixture("context_prose")
        if budget:
            result = composition.specify_v2(request, provider.reply)
            assert result.context == ("REQ-001.01",)
            assert [item.kind for item in provider.calls] == [
                V2ReasoningKind.SPECIFICATION, V2ReasoningKind.SPECIFICATION,
                V2ReasoningKind.SPECIFICATION_REVIEW]
            assert provider.calls[0].facts == provider.calls[1].facts
            assert "invalid: Preserve existing classes and tests" in provider.calls[1].correction
            assert "REQ-002.02" in provider.calls[1].correction
            assert len(list(tmp_path.glob("*-v2-frozen-specification.json"))) == 1
        else:
            with pytest.raises(EngineeringError, match="permitted IDs"):
                composition.specify_v2(request, provider.reply)
            assert len(provider.calls) == 1
            assert not list(tmp_path.glob("*-v2-frozen-specification.json"))
        rejected = json.loads(next(tmp_path.glob("*-v2-specification-rejected.json")).read_text())
        assert rejected["exhausted"] is (not budget)

    def test_old_ellipsized_quote_is_corrected_to_selectable_reference(self, tmp_path: Path) -> None:
        composition = Composition()
        task = (Path(__file__).resolve().parents[2] / "examples/smoke/task.md").read_text()
        request = V2SpecificationRequest(task, composition.journal_factory(tmp_path))
        provider = V2SpecificationFixture("old_quote")
        result = composition.specify_v2(request, provider.reply)
        assert result.behaviours[0].requirements == ("REQ-002.02",)
        assert result.behaviours[0].behaviour.request_excerpt == (
            "Return Python str.lower() for empty strings,\nUnicode and ordinary input.")
        assert [item.kind for item in provider.calls] == [
            V2ReasoningKind.SPECIFICATION, V2ReasoningKind.SPECIFICATION, V2ReasoningKind.SPECIFICATION_REVIEW]
        assert provider.calls[0].facts == provider.calls[1].facts
        assert "Response contract rejection:" in provider.calls[1].correction
        assert len(list(tmp_path.glob("*-v2-response-rejected.json"))) == 1
        assert not list(tmp_path.glob("*-v2-specification-rejected.json"))
