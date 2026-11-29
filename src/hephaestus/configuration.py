"""Immutable defaults; composition supplies configuration to behavioural services."""

from dataclasses import dataclass


@dataclass(frozen=True)
class EngineeringLimits:
    authority_chars: int = 128_000
    diff_chars: int = 400_000
    review_chars: int = 400_000
    consultations: int = 2
    proposal_files: int = 40
    file_bytes: int = 512_000
    default_attempts: int = 3
    default_timeout: int = 900
    max_timeout: int = 7200
    max_attempts: int = 10
    class_lines: int = 100
    parameters: int = 2
    branches: int = 3
