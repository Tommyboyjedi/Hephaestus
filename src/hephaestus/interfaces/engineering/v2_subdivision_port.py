from typing import Protocol

from hephaestus.data_classes.engineering.v2_subdivision_request import V2SubdivisionRequest
from hephaestus.data_classes.reports.behaviour import Behaviour


class V2SubdivisionPort(Protocol):
    def plan(self, request: V2SubdivisionRequest) -> tuple[Behaviour, ...]: ...
