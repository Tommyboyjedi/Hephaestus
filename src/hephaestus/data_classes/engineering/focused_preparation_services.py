from dataclasses import dataclass

from hephaestus.interfaces.engineering.focused_tests_port import FocusedTestsPort
from hephaestus.interfaces.engineering.role_authority_port import RoleAuthorityPort
from hephaestus.interfaces.repository.checkpoint_port import CheckpointPort
from hephaestus.interfaces.validation.quality_plan_port import QualityPlanPort
from hephaestus.interfaces.validation.registry_update_port import RegistryUpdatePort
from hephaestus.interfaces.validation.standards_port import StandardsPort


@dataclass(frozen=True)
class FocusedPreparationServices:
    authority: RoleAuthorityPort
    registry: RegistryUpdatePort
    focused_tests: FocusedTestsPort
    standards: StandardsPort
    checkpoints: CheckpointPort
    quality: QualityPlanPort
