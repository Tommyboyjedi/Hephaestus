import hashlib
import json
from dataclasses import asdict
from datetime import UTC, datetime
from subprocess import TimeoutExpired
from time import monotonic

from hephaestus.configuration.v2_pi_settings import V2PiSettings
from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.data_classes.engineering.v2_pi_services import V2PiServices
from hephaestus.data_classes.verification.process_spec import ProcessSpec
from hephaestus.exceptions.engineering_error import EngineeringError


class V2PiTransport:
    def __init__(self, settings: V2PiSettings, services: V2PiServices) -> None:
        self.settings = settings
        self.services = services
        self.calls = 0

    def invoke(self, commission: V2Commission) -> str:
        settings, config = self.settings, self.settings.config
        directory = settings.working_directory
        if (not settings.confirmed_shared_bridge or config.provider != "rackai" or not config.model.strip()
                or not config.executable.strip() or not 1 <= config.timeout <= settings.limits.max_timeout
                or config.total_calls < 1 or not config.prefix or not directory.is_dir()
                or directory.resolve() != directory or not config.agent_dir.is_dir()
                or config.agent_dir.resolve() != config.agent_dir
                or directory.is_relative_to(settings.journal.root.resolve())
                or settings.journal.root.resolve().is_relative_to(directory)):
            raise EngineeringError("V2 PI requires explicitly confirmed isolated RackAI configuration")
        if self.calls >= min(config.total_calls, settings.limits.role_invocations):
            raise EngineeringError("V2 PI campaign call budget exhausted")
        extension = self.services.extension.arguments(config)
        system = self.services.prompts.system(commission.kind, settings.limits)
        prompt = json.dumps(asdict(commission), ensure_ascii=False)
        if len((system + prompt).encode()) > settings.limits.review_chars:
            raise EngineeringError("V2 PI commission exceeds evidence budget")
        command = (*config.prefix, config.executable, "--print", "--mode", "text", "--no-session",
                   "--no-extensions", *extension, "--no-mcp", "--no-skills", "--no-prompt-templates",
                   "--no-context-files", "--agent-dir", str(config.agent_dir),
                   "--provider", config.provider, "--model", config.model,
                   "--system-prompt", system, "--no-tools",
                   "Answer the bounded engineering commission supplied through stdin.")
        self.calls += 1
        metadata = {"call": self.calls, "kind": commission.kind, "provider": config.provider,
                    "started_at_utc": datetime.now(UTC).isoformat(),
                    "configured_model": config.model, "actual_model": None, "tokens": None,
                    "input_bytes": len(prompt.encode()), "system_sha256": hashlib.sha256(system.encode()).hexdigest(),
                    "commission_sha256": hashlib.sha256(prompt.encode()).hexdigest()}
        settings.journal.record("v2-pi-invocation", json.dumps({
            **metadata, "system": system, "commission": prompt}))
        started = monotonic()
        status, code, output_bytes = "execution_failed", None, None
        try:
            result = self.services.runner.execute(ProcessSpec(command, directory, config.timeout, prompt))
            code, output_bytes = result.code, len(result.stdout.encode())
            if code:
                raise EngineeringError("V2 PI process failed for " + commission.kind.value)
            if not result.stdout.strip() or output_bytes > settings.limits.review_chars:
                raise EngineeringError("V2 PI returned empty or oversized output")
            status = "process_returned"
            return result.stdout
        except TimeoutExpired as error:
            status = "timeout"
            raise EngineeringError("V2 PI invocation timed out") from error
        finally:
            settings.journal.record("v2-pi-metrics", json.dumps({
                **metadata, "status": status, "exit_code": code, "output_bytes": output_bytes,
                "finished_at_utc": datetime.now(UTC).isoformat(),
                "elapsed_seconds": monotonic() - started}))
