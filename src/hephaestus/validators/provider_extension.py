import hashlib
from pathlib import Path

from hephaestus.configuration.pi_config import PiConfig
from hephaestus.exceptions.engineering_error import EngineeringError


class ProviderExtension:
    def arguments(self, config: PiConfig) -> tuple[str, ...]:
        name, digest = config.provider_extension, config.provider_extension_sha256
        if config.provider != "rackai":
            if name or digest:
                raise EngineeringError("Explicit extension is restricted to the RackAI provider")
            return ()
        if not name or not digest:
            raise EngineeringError("RackAI requires an explicitly approved provider extension and SHA256")
        path = Path(name)
        if not path.is_absolute() or path.resolve(strict=True) != path or not path.is_file():
            raise EngineeringError("Provider extension must be a canonical absolute regular file")
        with path.open("rb") as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
        if actual != digest:
            raise EngineeringError("Provider extension SHA256 does not match operator approval")
        return ("--extension", str(path))
