from typing import Protocol

from hephaestus.data_classes.reports.json_record import JsonRecord
from hephaestus.data_classes.reports.role_response import RoleResponse


class PayloadParserPort(Protocol):
    def parse(self, record: JsonRecord, kind: str) -> RoleResponse: ...
