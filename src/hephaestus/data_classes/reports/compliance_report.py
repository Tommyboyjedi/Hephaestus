from dataclasses import dataclass

from hephaestus.data_classes.reports.compliance_finding import ComplianceFinding


@dataclass(frozen=True)
class ComplianceReport:
    findings: tuple[ComplianceFinding, ...]
    codes: tuple[int, ...] = ()
    logs: tuple[str, ...] = ()
