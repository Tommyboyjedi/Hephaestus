import hashlib
from dataclasses import replace
from pathlib import Path

import pytest

from hephaestus.configuration.pi_config import PiConfig
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.validators.provider_extension import ProviderExtension


class TestProviderExtension:
    def test_exact_approved_entrypoint(self, tmp_path: Path) -> None:
        path = tmp_path / "rackai.ts"
        path.write_text("export default function register() {}")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        config = PiConfig("pi", "rackai", "maxi-brain", 30, tmp_path,
                          provider_extension=str(path), provider_extension_sha256=digest)
        validator = ProviderExtension()
        assert validator.arguments(config) == ("--extension", str(path))
        path.write_text("changed")
        with pytest.raises(EngineeringError, match="SHA256"):
            validator.arguments(config)

    def test_missing_and_non_rackai_approval(self, tmp_path: Path) -> None:
        config = PiConfig("pi", "rackai", "maxi-brain", 30, tmp_path)
        with pytest.raises(EngineeringError, match="explicitly approved"):
            ProviderExtension().arguments(config)
        config = replace(config, provider="bridge")
        assert ProviderExtension().arguments(config) == ()
        with pytest.raises(EngineeringError, match="restricted"):
            ProviderExtension().arguments(replace(config, provider_extension="anything"))

    def test_relative_directory_and_symlink_rejected(self, tmp_path: Path) -> None:
        path = tmp_path / "rackai.ts"
        path.write_text("approved")
        link = tmp_path / "link.ts"
        link.symlink_to(path)
        config = PiConfig("pi", "rackai", "maxi-brain", 30, tmp_path,
                          provider_extension_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        for name in ("rackai.ts", str(tmp_path), str(link)):
            with pytest.raises(EngineeringError, match="canonical absolute regular"):
                ProviderExtension().arguments(replace(config, provider_extension=name))
