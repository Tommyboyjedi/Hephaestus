from dataclasses import dataclass

from hephaestus.interfaces.validation.binding_audit_port import BindingAuditPort
from hephaestus.interfaces.validation.duplication_port import DuplicationPort
from hephaestus.interfaces.validation.registry_port import RegistryPort
from hephaestus.interfaces.validation.syntax_port import SyntaxPort


@dataclass(frozen=True)
class AuditServices:
    registry: RegistryPort
    bindings: BindingAuditPort
    syntax: SyntaxPort
    duplication: DuplicationPort
