import json
import shutil
from dataclasses import asdict, replace
from pathlib import Path
from tempfile import TemporaryDirectory

from hephaestus.data_classes.verification.v2_test_run import V2TestRun
from hephaestus.data_classes.verification.v2_verification_request import V2VerificationRequest
from hephaestus.data_classes.verification.v2_verification_services import V2VerificationServices
from hephaestus.exceptions.engineering_error import EngineeringError


class V2Verification:
    def __init__(self, services: V2VerificationServices) -> None:
        self.services = services

    def pytest(self, request: V2VerificationRequest) -> V2TestRun:
        command = request.command
        if not command or not (Path(command[0]).name == "pytest" or (
                Path(command[0]).name.startswith("python") and command[1:3] == ("-m", "pytest"))):
            raise EngineeringError("V2 structured verification requires a trusted pytest command")
        if request.journal.root.resolve().is_relative_to(request.root.resolve()):
            raise EngineeringError("V2 verification journal must be outside the candidate")
        before = self.services.inventory.scan(request.root)
        with TemporaryDirectory(prefix="v2-verification-", dir=request.journal.root) as directory:
            target = Path(directory) / "candidate"
            shutil.copytree(request.root, target)
            if self.services.inventory.scan(target) != before:
                raise EngineeringError("V2 verification view differs from canonical candidate")
            report = target / ".hephaestus-v2.xml"
            if report.exists() or report.is_symlink():
                raise EngineeringError("V2 reserved pytest report already exists")
            command = (*command, "-o", "junit_family=xunit1", "--junitxml=.hephaestus-v2.xml")
            result = self.services.verifier.execute(command, target)
            if not self.services.inventory.scan(target).includes(before):
                raise EngineeringError("V2 verifier changed pinned verification inputs")
            assessment = self.services.reports.read(report, result.code)
            record = request.journal.record("v2-pytest", json.dumps({
                "candidate": before.fingerprint, "command": command, "result": asdict(result),
                "assessment": asdict(assessment),
            }))
        if self.services.inventory.scan(request.root) != before:
            raise EngineeringError("V2 verifier changed canonical candidate")
        return replace(assessment, evidence=record.name)
