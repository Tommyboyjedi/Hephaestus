import json
import re
from dataclasses import asdict

from hephaestus.data_classes.engineering.candidate_check_services import CandidateCheckServices
from hephaestus.data_classes.engineering.delivery_request import DeliveryRequest
from hephaestus.data_classes.engineering.standards_request import StandardsRequest
from hephaestus.data_classes.engineering.verification_request import VerificationRequest
from hephaestus.data_classes.reports.compliance_finding import ComplianceFinding
from hephaestus.data_classes.reports.compliance_report import ComplianceReport
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.team_port import TeamPort


class CandidateChecks:
    def __init__(self, team: TeamPort, services: CandidateCheckServices) -> None:
        self.team = team
        self.services = services

    def tests(self, request: DeliveryRequest, paths: tuple[str, ...]) -> ComplianceReport:
        findings = self._test_structure(request, paths)
        lint = self._command(request, self.services.quality.lint_command())
        report = ComplianceReport((*findings, *lint.findings), lint.codes, lint.logs)
        request.journal.record("test-compliance", json.dumps(asdict(report)))
        return report

    def source(self, request: DeliveryRequest) -> ComplianceReport:
        request.workspace.assert_frozen(request.frozen)
        policy = request.job.policy
        manifest = request.workspace.current_manifest()
        changed = tuple(item.path for item in manifest.entries
            if request.workspace.baseline.get(item.path) != item.digest
            and policy.matches(item.path, policy.source) and not policy.matches(item.path, policy.tests)
            and not policy.is_protected(item.path))
        tests = tuple(item.path for item in manifest.entries if policy.matches(item.path, policy.tests)
                      and not request.workspace.baseline.contains(item.path))
        findings = list(self._test_structure(request, tests))
        try:
            self.services.standards.check(StandardsRequest(request.baseline, request.root, changed,
                                                           request.contracts, policy.exceptions))
        except (EngineeringError, SyntaxError) as error:
            findings.extend(self._classify("source-structure", str(error)))
        try:
            for issue in self.services.compliance.inspect(request.root):
                findings.extend(self._classify("registry-audit", issue))
        except SyntaxError as error:
            findings.extend(self._classify("registry-audit", str(error)))
        results = tuple(self._command(request, command) for command in self.services.quality.commands(request.root))
        report = ComplianceReport(tuple(dict.fromkeys((*findings, *(finding for result in results
            for finding in result.findings)))), tuple(code for result in results for code in result.codes),
            tuple(log for result in results for log in result.logs))
        request.journal.record("source-compliance", json.dumps(asdict(report)))
        return report

    def _test_structure(self, request: DeliveryRequest, paths: tuple[str, ...]) -> tuple[ComplianceFinding, ...]:
        try:
            self.services.standards.check_tests(StandardsRequest(request.baseline, request.root,
                                                               paths, (), (), request.scope))
        except (EngineeringError, SyntaxError) as error:
            return self._classify("test-structure", str(error))
        return ()

    def _command(self, request: DeliveryRequest, command: tuple[str, ...]) -> ComplianceReport:
        code = self.team.verify(VerificationRequest(request.root, request.journal, command))
        logs = request.journal.verification_logs(1)
        if not code:
            return ComplianceReport((), (code,), logs)
        if "gitleaks" in command:
            raise EngineeringError("Mandatory secret scan failed; no refactoring authority granted")
        if code != 1:
            raise EngineeringError("Mandatory quality command failed to execute: " + logs[0])
        output = str(json.loads(logs[0])["output"])
        gate = next((name for name in ("ruff", "mypy", "pytest") if name in command), "quality")
        findings = self._classify(gate, output)
        return ComplianceReport(findings, (code,), logs)

    def _classify(self, gate: str, diagnostic: str) -> tuple[ComplianceFinding, ...]:
        if gate == "ruff":
            blocks = re.split(r"(?m)(?=^[A-Z]+[0-9]{3,4}\b)", diagnostic)
            codes = tuple(dict.fromkeys(re.findall(r"(?m)^([A-Z]+[0-9]{3,4})\b", diagnostic)))
            return tuple(ComplianceFinding(gate + ":" + code, "\n".join(
                block.strip() for block in blocks if block.startswith(code + " "))) for code in codes) or (
                    ComplianceFinding(gate, diagnostic),)
        codes = tuple(dict.fromkeys(re.findall(r"\bENG-[0-9]{3}\b", diagnostic)))
        return tuple(ComplianceFinding(code, diagnostic) for code in codes) or (
            ComplianceFinding(gate, diagnostic),)
