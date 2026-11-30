from dataclasses import dataclass

from hephaestus.interfaces.engineering.focused_tests_port import FocusedTestsPort
from hephaestus.interfaces.engineering.functional_tests_port import FunctionalTestsPort
from hephaestus.interfaces.engineering.refactor_port import RefactorPort
from hephaestus.interfaces.engineering.role_authority_port import RoleAuthorityPort
from hephaestus.interfaces.repository.checkpoint_port import CheckpointPort
from hephaestus.interfaces.validation.registry_update_port import RegistryUpdatePort
from hephaestus.interfaces.validation.standards_port import StandardsPort


@dataclass(frozen=True)
class FocusedPreparationServices:
    authority: RoleAuthorityPort
    registry: RegistryUpdatePort
    focused_tests: FocusedTestsPort
    standards: StandardsPort
    checkpoints: CheckpointPort
    functional: FunctionalTestsPort
    refactor: RefactorPort
