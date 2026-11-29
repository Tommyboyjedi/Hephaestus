import json
from pathlib import Path

import pytest

from hephaestus.data_classes.engineering.standards_request import StandardsRequest
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from hephaestus.validators.contract_inspection import ContractInspection
from hephaestus.validators.standards import Standards
from tests.validators.fixture_reports import FixtureReports


class TestControls3:
    def test_duplicate_implementation_contract_rejected(self) -> None:
        contract = {"implementation_file": "src/a.py", "implementation": "A",
                    "protocol_file": "src/a.py", "protocol": "Port",
                    "consumer_file": "src/b.py", "consumer": "B"}
        with pytest.raises(EngineeringError, match="Duplicate implementation"):
            FixtureReports.contracts(json.dumps([contract, contract]))

    def test_existing_modified_class_needs_own_contract_or_exception(self, tmp_path: Path) -> None:
        base, candidate = tmp_path / "base", tmp_path / "candidate"
        (base / "src/demo/services").mkdir(parents=True)
        (candidate / "src/demo/services").mkdir(parents=True)
        (base / "src/demo/services/legacy.py").write_text("class Legacy:\n    def run(self) -> int: return 1\n")
        (candidate / "src/demo/services/legacy.py").write_text("class Legacy:\n    def run(self) -> int: return 2\n")
        with pytest.raises(EngineeringError, match="Missing modified behavioural contract"):
            Standards(Composition().syntax(), ContractInspection()).check(
                StandardsRequest(base, candidate, ("src/demo/services/legacy.py",), (), ()))
        Standards(Composition().syntax(), ContractInspection()).check(
            StandardsRequest(base, candidate, ("src/demo/services/legacy.py",), (), ("src/demo/services/legacy.py:Legacy",)))

    @pytest.mark.parametrize(("code", "reason"), [
        ("def work() -> None: pass\n", "ENG-001"),
        ("def work(a: int, b: int, c: int) -> None: pass\n", "ENG-004"),
        ("def work(a: Any) -> None: pass\n", "ENG-005"),
        ("def work(*args: int) -> None: pass\n", "ENG-004"),
        (("def work() -> None:\n    match 1:\n        case 1: pass\n"
          "        case 2: pass\n        case 3: pass\n        case _: pass\n"), "ENG-006"),
    ])
    def test_target_rules_include_standalone_functions(self,
            tmp_path: Path, code: str, reason: str) -> None:
        base, candidate = tmp_path / "base", tmp_path / "candidate"
        base.mkdir()
        candidate.mkdir()
        (candidate / "service.py").write_text(code)
        with pytest.raises(EngineeringError, match=reason):
            Standards(Composition().syntax(), ContractInspection()).check(
                StandardsRequest(base, candidate, ("service.py",), (), ()))
