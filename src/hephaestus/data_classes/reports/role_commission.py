from dataclasses import dataclass

from hephaestus.data_classes.reports.role_response import RoleResponse


@dataclass(frozen=True)
class RoleCommission:
    response: RoleResponse
    rejections: int
