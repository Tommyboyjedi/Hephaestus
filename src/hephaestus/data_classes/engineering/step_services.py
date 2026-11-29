from dataclasses import dataclass

from hephaestus.interfaces.engineering.role_authority_port import RoleAuthorityPort
from hephaestus.interfaces.validation.standards_port import StandardsPort


@dataclass(frozen=True)
class StepServices:
    authority: RoleAuthorityPort
    standards: StandardsPort
