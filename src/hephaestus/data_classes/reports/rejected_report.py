from dataclasses import dataclass


@dataclass(frozen=True)
class RejectedReport:
    """Controller-side representation of an invalid model submission."""

    diagnostic: str
