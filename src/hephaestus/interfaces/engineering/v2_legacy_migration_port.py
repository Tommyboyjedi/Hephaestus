from typing import Protocol

from hephaestus.data_classes.engineering.v2_campaign_request import V2CampaignRequest
from hephaestus.data_classes.reports.file_change import FileChange


class V2LegacyMigrationPort(Protocol):
    def compile(self, request: V2CampaignRequest) -> tuple[FileChange, ...]: ...
