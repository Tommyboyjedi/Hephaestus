import json
import shutil
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory

from hephaestus.data_classes.engineering.v2_leaf_request import V2LeafRequest
from hephaestus.data_classes.verification.v2_diagnostic_request import V2DiagnosticRequest
from hephaestus.data_classes.verification.v2_static_check_services import V2StaticCheckServices
from hephaestus.exceptions.engineering_error import EngineeringError


class V2StaticChecks:
    def __init__(self, services: V2StaticCheckServices) -> None:
        self.services = services

    def inspect(self, request: V2LeafRequest, test_only: bool) -> tuple[str, ...]:
        commands = self.services.quality.commands(request.root)
        lint = tuple(command for command in commands if command[:3] == ("python", "-m", "ruff"))
        typing = tuple(command for command in commands if command[:3] == ("python", "-m", "mypy"))
        if len(lint) != 1 or (not test_only and len(typing) != 1):
            raise EngineeringError("V2 static checks require mandatory Ruff and mypy commands")
        ruff = (*lint[0][:-1], "./" + request.test_path, "--output-format=json") if test_only else (
            *lint[0], "--output-format=json")
        findings = self._run(request, ruff)
        if test_only:
            return findings
        return (*findings, *self._run(request, (*typing[0], "--output=json", "--no-error-summary")))

    def _run(self, request: V2LeafRequest, command: tuple[str, ...]) -> tuple[str, ...]:
        before = self.services.inventory.scan(request.root)
        with TemporaryDirectory(prefix="v2-static-", dir=request.journal.root) as directory:
            target = Path(directory) / "candidate"
            shutil.copytree(request.root, target)
            if self.services.inventory.scan(target) != before:
                raise EngineeringError("V2 static check view differs from canonical candidate")
            result = self.services.verifier.execute(command, target)
            request.journal.record("v2-static-check", json.dumps({
                "candidate": before.fingerprint, "command": command, "result": asdict(result)}))
            if not self.services.inventory.scan(target).includes(before):
                raise EngineeringError("V2 static analyzer changed pinned source")
            findings = self.services.reader.read(V2DiagnosticRequest(
                target, before, command[2], result, request.policy.limits.review_chars))
        if self.services.inventory.scan(request.root) != before:
            raise EngineeringError("V2 static analyzer changed canonical candidate")
        return findings
