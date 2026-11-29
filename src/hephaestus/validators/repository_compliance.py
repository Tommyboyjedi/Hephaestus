from pathlib import Path

from hephaestus.interfaces.validation.architecture_audit_port import ArchitectureAuditPort


class RepositoryCompliance:
    def __init__(self, auditor: ArchitectureAuditPort) -> None:
        self.auditor = auditor

    def inspect(self, root: Path) -> tuple[str, ...]:
        try:
            return self.auditor.audit(root)
        except (OSError, UnicodeError, SyntaxError, ValueError, KeyError, TypeError) as error:
            return ("Repository architecture cannot be validated: " + str(error),)
