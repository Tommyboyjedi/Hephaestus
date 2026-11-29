from dataclasses import dataclass


@dataclass(frozen=True)
class JsonRecord:
    """A wire-format value, never a domain dictionary."""

    text: str
