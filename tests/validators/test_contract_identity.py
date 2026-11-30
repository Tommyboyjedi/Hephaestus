import json
import shutil
from dataclasses import replace
from pathlib import Path

import pytest

from hephaestus.data_classes.architecture.contract import Contract
from hephaestus.data_classes.engineering.standards_request import StandardsRequest
from hephaestus.data_classes.reports.architect_plan import ArchitectPlan
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from hephaestus.validators.standards import Standards


class TestContractIdentity:
    @pytest.fixture
    def plan(self, tmp_path: Path) -> ArchitectPlan:
        fixture = Path(__file__).resolve().parents[2] / "examples/smoke/project"
        shutil.copytree(fixture, tmp_path / "candidate")
        root = tmp_path / "candidate"
        contract = Contract("src/demo/services/lower_formatter.py", "LowerFormatter",
                            "src/demo/interfaces/formatter.py", "Formatter",
                            "src/demo/services/report.py", "Report")
        registry = json.loads((root / "architecture.json").read_text())
        registry["bindings"].append({
            "implementation": "services.lower_formatter.LowerFormatter",
            "port": "interfaces.formatter.Formatter",
            "consumer_module": "services.report", "receiver": "self._formatter",
            "annotation_sites": ["services.report.Report.__init__.formatter"]})
        (root / "architecture.json").write_text(json.dumps(registry))
        return ArchitectPlan("Reuse Formatter", (contract,), (contract.implementation_file,),
                             ("Preserve existing behavior",), ("Lowercase",))

    def test_exact_qualified_names_resolve_before_source_exists(self, tmp_path: Path, plan: ArchitectPlan) -> None:
        root = tmp_path / "candidate"
        contract = replace(plan.contracts[0], implementation="services.lower_formatter.LowerFormatter",
                           protocol="interfaces.formatter.Formatter", consumer="services.report.Report")
        qualified = replace(plan, contracts=(contract,))
        before = (root / "architecture.json").read_bytes()
        assert not (root / contract.implementation_file).exists()
        assert Composition().contracts().prepare(root, qualified) == plan
        assert (root / "architecture.json").read_bytes() == before
        baseline = Path(__file__).resolve().parents[2] / "examples/smoke/project"
        (root / contract.implementation_file).write_text(
            "class LowerFormatter:\n    def format(self, value: str) -> str:\n        return value.lower()\n")
        assert Composition().contracts().check(root, contract) == plan.contracts[0]
        Standards(Composition().syntax(), Composition().contracts()).check(
            StandardsRequest(baseline, root, (contract.implementation_file,), (contract,), ()))

    @pytest.mark.parametrize(("field", "value", "diagnostic"), [
        ("implementation", "services.wrong.LowerFormatter", "does not match module"),
        ("implementation", "services.lower_formatter.services.lower_formatter.LowerFormatter", "does not match module"),
        ("protocol", "interfaces.wrong.Formatter", "does not match module"),
        ("consumer", "services.report.Other", "class absent outside planned scope"),
        ("implementation", "WrongFormatter", "not registered"),
        ("implementation_file", "src/demo/services/unknown.py", "path absent"),
        ("implementation_file", "../escape.py", "Invalid relative path"),
    ])
    def test_invalid_identity_is_rejected_before_development(self, tmp_path: Path, plan: ArchitectPlan,
                                                            field: str, value: str, diagnostic: str) -> None:
        contract = replace(plan.contracts[0], **{field: value})
        with pytest.raises(EngineeringError, match=diagnostic):
            Composition().contracts().prepare(tmp_path / "candidate", replace(plan, contracts=(contract,)))

    def test_duplicate_aliases_are_not_distinct_contracts(self, tmp_path: Path, plan: ArchitectPlan) -> None:
        first = plan.contracts[0]
        second = replace(first, implementation="services.lower_formatter.LowerFormatter")
        with pytest.raises(EngineeringError, match="Duplicate implementation contract"):
            Composition().contracts().prepare(tmp_path / "candidate", replace(plan, contracts=(first, second)))
