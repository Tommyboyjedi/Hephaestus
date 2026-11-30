from __future__ import annotations

from enum import StrEnum


class Role(StrEnum):
    SPECIFICATOR = "specificator"
    ARCHITECT = "architect"
    TESTER = "tester"
    DEVELOPER = "developer"
    REVIEWER = "reviewer"
