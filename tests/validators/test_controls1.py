import json
from pathlib import Path

import pytest

from hephaestus.configuration.review_criteria import ReviewCriteria
from hephaestus.data_classes.engineering.standards_request import StandardsRequest
from hephaestus.data_classes.reports.file_change import FileChange
from hephaestus.data_classes.reports.file_proposal import FileProposal
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition
from hephaestus.services.file_inventory import FileInventory
from hephaestus.services.workspace import Workspace
from hephaestus.validators.standards import Standards
from tests.validators.control_fixtures import ControlFixtures
from tests.validators.fixture_reports import FixtureReports


class TestControls1:
    @pytest.fixture
    def workspace(self, tmp_path: Path) -> Workspace:
        return ControlFixtures.workspace(tmp_path)

    @pytest.mark.parametrize("name", ["tests/test_existing.py", "tests/test_new.py",
                                      "../escape.py", "src/locked.py", "src/conftest.py",
                                      "src/package.json", ".github/workflows/ci.yml"])
    def test_developer_rejects_protected_paths(self, workspace: Workspace, name: str) -> None:
        before = FileInventory().scan(workspace.root)
        with pytest.raises(EngineeringError):
            workspace.apply(Role.DEVELOPER, ControlFixtures.change(name))
        assert FileInventory().scan(workspace.root) == before

    def test_tester_can_only_add_tests(self, workspace: Workspace) -> None:
        workspace.apply(Role.TESTER, ControlFixtures.change("tests/test_new.py"))
        for name in ("tests/test_new.py", "tests/test_existing.py", "src/main.py"):
            with pytest.raises(EngineeringError):
                workspace.apply(Role.TESTER, ControlFixtures.change(name))

    def test_reviewer_cannot_write(self, workspace: Workspace) -> None:
        with pytest.raises(EngineeringError):
            workspace.apply(Role.REVIEWER, ControlFixtures.change("src/main.py"))

    def test_batch_authorized_before_any_write(self, workspace: Workspace) -> None:
        with pytest.raises(EngineeringError):
            workspace.apply(Role.DEVELOPER, FileProposal("fixture", (
                FileChange("src/main.py", "x = 1"), FileChange("tests/test_existing.py", "pass")), "summary"))
        assert not (workspace.root / "src/main.py").exists()

    def test_frozen_hash_detects_tampering(self, workspace: Workspace) -> None:
        frozen = workspace.freeze_tests()
        (workspace.root / "tests/test_existing.py").write_text("pass")
        with pytest.raises(EngineeringError):
            workspace.assert_frozen(frozen)

    def test_contract_required_for_new_behaviour(self, tmp_path: Path) -> None:
        base, candidate = tmp_path / "base", tmp_path / "candidate"
        base.mkdir()
        candidate.mkdir()
        (candidate / "service.py").write_text("class Service:\n    def run(self) -> None: pass\n")
        with pytest.raises(EngineeringError, match="Missing"):
            Standards(Composition().syntax(), Composition().contracts()).check(
                StandardsRequest(base, candidate, ("service.py",), (), ()))

    def test_contract_checks_consumer(self, tmp_path: Path) -> None:
        base, candidate = tmp_path / "base", tmp_path / "candidate"
        for root in (base, candidate):
            for category in ("interfaces", "services", "controllers"):
                (root / "src/demo" / category).mkdir(parents=True)
        port = "src/demo/interfaces/port.py"
        service = "src/demo/services/service.py"
        consumer = "src/demo/controllers/consumer.py"
        (candidate / port).write_text(
            "from typing import Protocol\nclass Port(Protocol):\n"
            "    def run(self) -> None: ...\n")
        (candidate / service).write_text("class Service:\n    def run(self) -> None: pass\n")
        text = ("from demo.interfaces.port import Port\nclass Consumer:\n"
                "    def __init__(self, port: Port) -> None: self.port = port\n"
                "    def execute(self) -> None: return self.port.run()\n")
        (candidate / consumer).write_text(text)
        (base / consumer).write_text(text)
        contracts = FixtureReports.contracts(json.dumps([{"implementation_file": service,
            "implementation": "Service", "protocol_file": port, "protocol": "Port",
            "consumer_file": consumer, "consumer": "Consumer"}]))
        (candidate / "architecture.json").write_text(json.dumps({"exceptions": [], "bindings": [{
            "implementation": "services.service.Service", "port": "interfaces.port.Port",
            "consumer_module": "controllers.consumer", "receiver": "self.port",
            "annotation_sites": ["controllers.consumer.Consumer.__init__.port"]}]}))
        request = StandardsRequest(base, candidate, (service, port, consumer), contracts, ())
        Standards(Composition().syntax(), Composition().contracts()).check(request)
        path = candidate / consumer
        path.write_text(path.read_text().replace("return self.port.run()", "return 1"))
        with pytest.raises(EngineeringError, match="unused contract method"):
            Standards(Composition().syntax(), Composition().contracts()).check(request)
        path.write_text(path.read_text().replace("return 1", "return Service().run()"))
        with pytest.raises(EngineeringError, match="unused contract method"):
            Standards(Composition().syntax(), Composition().contracts()).check(request)

    def test_review_fails_closed(self) -> None:
        report = {"verdict": "approve", "findings": [], "solid": dict.fromkeys("SOLID", True),
                  "polymorphism": True, "test_adequacy": True, "engineering_compliant": True,
                  "evidence": dict.fromkeys([*"SOLID", "polymorphism", "tests", *ReviewCriteria().engineering_rules], "fixture evidence")}
        assert FixtureReports.approved(json.dumps(report))
        assert not FixtureReports.approved(json.dumps({**report, "findings": ["race"]}))
        assert not FixtureReports.approved(json.dumps({**report, "polymorphism": False}))
        assert not FixtureReports.approved(json.dumps({**report, "solid": {"S": True}}))
        assert not FixtureReports.approved(json.dumps({**report, "engineering_compliant": False}))
        assert not FixtureReports.approved(json.dumps({**report, "evidence": {"S": "only one rule"}}))
        del report["evidence"]["ENG-022"]
        assert not FixtureReports.approved(json.dumps(report))
