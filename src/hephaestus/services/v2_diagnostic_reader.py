import ast
import json
import re
from pathlib import Path

from hephaestus.data_classes.verification.v2_diagnostic_request import V2DiagnosticRequest
from hephaestus.exceptions.engineering_error import EngineeringError


class V2DiagnosticReader:
    def read(self, request: V2DiagnosticRequest) -> tuple[str, ...]:
        result = request.result
        if result.code not in (0, 1) or len(result.output.encode()) > request.max_bytes:
            raise EngineeringError("V2 static analyzer failed or exceeded evidence limit")
        try:
            if request.tool == "ruff":
                records: object = json.loads(result.output)
            elif request.tool == "mypy":
                lines = [line for line in result.output.splitlines() if line.strip()]
                warning = "/dev/null: No [mypy] section in config file"
                if warning in lines:
                    lines.remove(warning)
                records = [json.loads(line) for line in lines]
            else:
                raise EngineeringError("Unknown V2 static analyzer")
        except (ValueError, RecursionError) as error:
            raise EngineeringError("Invalid V2 static diagnostic JSON") from error
        if not isinstance(records, list):
            raise EngineeringError("V2 static diagnostics require a record array")
        findings = tuple(finding for record in records if (finding := self._finding(request, record)))
        if bool(findings) != (result.code == 1):
            raise EngineeringError("V2 static analyzer exit contradicts diagnostic evidence")
        return tuple(sorted(findings))

    def _finding(self, request: V2DiagnosticRequest, record: object) -> str:
        if not isinstance(record, dict):
            raise EngineeringError("Invalid V2 static diagnostic record")
        if request.tool == "ruff":
            location: object = record.get("location")
            if not isinstance(location, dict):
                raise EngineeringError("V2 Ruff finding requires a location")
            filename, line = record.get("filename"), location.get("row")
        else:
            severity = record.get("severity")
            if severity == "note":
                return ""
            if severity != "error":
                raise EngineeringError("Unknown V2 mypy diagnostic severity")
            filename, line = record.get("file"), record.get("line")
        code, message = record.get("code"), record.get("message")
        if (not isinstance(filename, str) or not filename or type(line) is not int
                or not isinstance(code, str) or not re.fullmatch(r"[a-zA-Z0-9_-]+", code)
                or not isinstance(message, str) or not message.strip()):
            raise EngineeringError("Incomplete V2 static diagnostic")
        path = (request.root / filename).resolve()
        if not path.is_relative_to(request.root.resolve()):
            raise EngineeringError("V2 static diagnostic outside candidate")
        relative = path.relative_to(request.root.resolve()).as_posix()
        if not request.manifest.contains(relative) or path.suffix != ".py":
            raise EngineeringError("V2 static diagnostic outside pinned Python files")
        method = self._method(path, line)
        return f"{request.tool.upper()} {relative}::{method} {code} {' '.join(message.split())}"

    def _method(self, path: Path, line: int) -> str:
        source = path.read_text(encoding="utf-8")
        if not 1 <= line <= len(source.splitlines()):
            raise EngineeringError("V2 diagnostic line outside pinned source")
        tree = ast.parse(source)
        methods = tuple(node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)
                        and node.lineno < line <= (node.end_lineno or node.lineno))
        return methods[0] if len(methods) == 1 else "@module"
