from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PiConfig:
    executable: str
    provider: str
    model: str
    timeout: int
    agent_dir: Path
    prefix: tuple[str, ...] = ()
    invocation_attempts: int = 2
    provider_extension: str = ""
    provider_extension_sha256: str = ""
    total_calls: int = 512
