import json
import shutil
from dataclasses import asdict
from pathlib import Path

from hephaestus.data_classes.engineering.verification_request import VerificationRequest
from hephaestus.data_classes.engineering.verification_services import VerificationServices
from hephaestus.data_classes.verification.red_assessment import RedAssessment
from hephaestus.exceptions.engineering_error import EngineeringError


class VerificationRunner:
    def __init__(self, services: VerificationServices) -> None:
        self.services = services

    def verify(self, request: VerificationRequest) -> int:
        return self._run(request, False).code

    def verify_red(self, request: VerificationRequest) -> RedAssessment:
        command = request.command
        pytest = Path(command[0]).name == "pytest" or (
            Path(command[0]).name.startswith("python") and command[1:3] == ("-m", "pytest"))
        return self._run(request, pytest)

    def _run(self, request: VerificationRequest, structured: bool) -> RedAssessment:
        root, journal = request.root, request.journal
        before = self.services.inventory.scan(root)
        target = journal.root / "verification-view"
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(root, target)
        try:
            command = request.command
            report = target / ".hephaestus-red.xml"
            if structured:
                if report.exists() or report.is_symlink():
                    raise EngineeringError("Reserved pytest red report path already exists")
                command = (*command, "-o", "junit_family=xunit1", "--junitxml=.hephaestus-red.xml")
            result = self.services.verifier.execute(command, target)
            journal.record("verification", json.dumps({
                "command": command, "code": result.code, "output": result.output}))
            if not self.services.inventory.scan(target).includes(before):
                raise EngineeringError("Verifier modified tracked inputs in its execution view")
            defects: tuple[str, ...] = ()
            if structured:
                defects = (self.services.red_evidence.inspect_focused(report, (request.test_paths, request.allow_satisfied, result.code))
                           if any("::" in path for path in request.test_paths)
                           else self.services.red_evidence.inspect(report, request.test_paths))
            outcomes = self.services.red_evidence.outcomes(report) if structured and not defects else ()
            assessment = RedAssessment(result.code, structured, defects, outcomes)
            if structured:
                phase = "green" if request.require_green else "red"
                journal.record(phase + "-assessment", json.dumps(asdict(assessment)))
                if request.require_green:
                    journal.record("green-selectors", json.dumps(request.test_paths))
                if report.is_file() and not report.is_symlink() and report.stat().st_size <= self.services.limits.review_chars:
                    journal.record(phase + "-xml", json.dumps(report.read_bytes().decode("utf-8", errors="replace")))
        finally:
            shutil.rmtree(target)
        if self.services.inventory.scan(root) != before:
            raise EngineeringError("Verifier modified canonical candidate")
        return assessment
