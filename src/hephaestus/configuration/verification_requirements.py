from dataclasses import dataclass


@dataclass(frozen=True)
class VerificationRequirements:
    lint: tuple[str, ...] = ("python", "-m", "ruff", "check", "--isolated", "--target-version", "py314", "--line-length", "100", ".")
    typing: tuple[str, ...] = ("python", "-m", "mypy", "--strict", "--no-incremental", "--config-file", "/dev/null")
    tests: tuple[str, ...] = ("python", "-m", "pytest", "-q", "-o", "addopts=", "--cov-branch", "--cov-config=/dev/null")
    secrets: tuple[str, ...] = ("gitleaks", "dir", ".", "--redact", "--no-banner")
    minimum_coverage: int = 90
