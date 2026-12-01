import json
from pathlib import Path

import pytest

from hephaestus.data_classes.verification.command_result import CommandResult
from hephaestus.data_classes.verification.v2_diagnostic_request import V2DiagnosticRequest
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.services.file_inventory import FileInventory
from hephaestus.services.v2_diagnostic_reader import V2DiagnosticReader


class TestV2DiagnosticReader:
    def _request(self, root: Path, result: tuple[str, CommandResult]) -> V2DiagnosticRequest:
        (root / "sample.py").write_text("class Sample:\n    def run(self) -> str:\n        return 'x'\n")
        return V2DiagnosticRequest(root, FileInventory().scan(root), *result, 10000)

    def test_ruff_and_mypy_records_are_bound_to_actual_methods(self, tmp_path: Path) -> None:
        ruff = {"filename": str(tmp_path / "sample.py"), "location": {"row": 3, "column": 9},
                "code": "F841", "message": "Unused variable"}
        request = self._request(tmp_path, ("ruff", CommandResult(1, json.dumps([ruff, ruff]))))
        reader = V2DiagnosticReader()
        finding = "RUFF sample.py::run F841 Unused variable"
        assert reader.read(request) == (finding, finding)
        mypy = {"file": "sample.py", "line": 3, "code": "assignment", "severity": "error",
                "message": "Incompatible types"}
        note = {"file": "sample.py", "line": 3, "severity": "note", "message": "Related note"}
        request = self._request(tmp_path, ("mypy", CommandResult(1, json.dumps(mypy) + "\n" + json.dumps(note) + "\n/dev/null: No [mypy] section in config file")))
        assert reader.read(request) == ("MYPY sample.py::run assignment Incompatible types",)
        ruff["location"] = {"row": 1, "column": 1}
        request = self._request(tmp_path, ("ruff", CommandResult(1, json.dumps([ruff]))))
        assert reader.read(request) == ("RUFF sample.py::@module F841 Unused variable",)

    @pytest.mark.parametrize(("tool", "code", "output"), [
        ("ruff", 0, "[]"),
        ("mypy", 0, ""),
        ("mypy", 0, "\n/dev/null: No [mypy] section in config file\n"),
    ])
    def test_clean_report(self, tmp_path: Path, tool: str, code: int, output: str) -> None:
        assert V2DiagnosticReader().read(self._request(tmp_path, (tool, CommandResult(code, output)))) == ()

    @pytest.mark.parametrize(("tool", "code", "output"), [
        ("ruff", 2, "[]"),
        ("ruff", 1, "[]"),
        ("ruff", 0, "broken"),
        ("ruff", 1, "{}"),
        ("ruff", 1, "[{}]"),
        ("ruff", 1, '[{"filename":"../outside.py","location":{"row":1},"code":"F841","message":"unused"}]'),
        ("ruff", 1, '[{"filename":"sample.py","location":{"row":99},"code":"F841","message":"unused"}]'),
        ("ruff", 1, '[{"filename":"missing.py","location":{"row":1},"code":"F841","message":"unused"}]'),
        ("mypy", 0, '{"file":"sample.py","line":3,"code":"assignment","severity":"error","message":"error"}'),
        ("mypy", 1, '{"severity":"warning"}'),
        ("mypy", 0, " " * 10001),
        ("mypy", 0, "/dev/null: No [mypy] section in config file\nunknown warning"),
        ("mypy", 1, "/dev/null: No [mypy] section in config file"),
    ])
    def test_invalid_or_unpinned_report_fails_closed(self, tmp_path: Path, tool: str,
                                                    code: int, output: str) -> None:
        with pytest.raises(EngineeringError):
            V2DiagnosticReader().read(self._request(tmp_path, (tool, CommandResult(code, output))))
