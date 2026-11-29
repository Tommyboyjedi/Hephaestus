from __future__ import annotations

from enum import StrEnum


class Role(StrEnum):
    ARCHITECT = "architect"
    TESTER = "tester"
    DEVELOPER = "developer"
    REVIEWER = "reviewer"
