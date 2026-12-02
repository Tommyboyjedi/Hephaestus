"""Operator-facing execution and durable outcome reporting for the pinned V2 smoke."""

import argparse
import hashlib
import json
import subprocess
import tomllib
from datetime import UTC, datetime
from pathlib import Path
from time import monotonic

from hephaestus.configuration.pi_config import PiConfig
from hephaestus.configuration.policy import Policy
from hephaestus.configuration.v2_pi_settings import V2PiSettings
from hephaestus.data_classes.engineering.v2_campaign_request import V2CampaignRequest
from hephaestus.data_classes.engineering.v2_campaign_result import V2CampaignResult
from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.data_classes.engineering.v2_leaf_inputs import V2LeafInputs
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition


class V2SmokeExecution:
    def run(self, request: V2CampaignRequest, args: argparse.Namespace) -> int:
        output = request.journal.root.parent
        started, wall_start = monotonic(), datetime.now(UTC).isoformat()
        result: V2CampaignResult | None = None
        diagnostic, exit_code, outcome = "Unexpected campaign exception", 2, "aborted"
        try:
            inputs = self._inputs(request, args)
            result = Composition().run_v2_campaign(request, inputs)
            diagnostic = result.diagnostic
            exit_code, outcome = (0, "accepted") if result.accepted else (1, "blocked")
        except (EngineeringError, OSError, ValueError, KeyError, TypeError,
                subprocess.SubprocessError, KeyboardInterrupt) as error:
            diagnostic = str(error) or type(error).__name__
        finally:
            fingerprint = None
            try:
                fingerprint = Composition().inventory.scan(request.root).fingerprint
            except (EngineeringError, OSError) as error:
                diagnostic = diagnostic + "; candidate scan failed: " + str(error)
                exit_code, outcome = 2, "aborted"
            accepted = tuple(request.journal.root.glob("*-v2-accepted-manifest.json"))
            if outcome == "accepted" and (result is None or fingerprint != result.manifest.fingerprint
                                          or len(accepted) != 1):
                diagnostic = "V2 accepted result has inconsistent manifest evidence"
                exit_code, outcome = 2, "aborted"
            calls = tuple(request.journal.root.glob("*-v2-pi-invocation.json"))
            metrics = tuple(request.journal.root.glob("*-v2-pi-metrics.json"))
            status = {"status": outcome, "diagnostic": diagnostic, "elapsed_seconds": monotonic() - started,
                      "started_at_utc": wall_start, "finished_at_utc": datetime.now(UTC).isoformat(),
                      "manifest": fingerprint, "packages": len(result.packages) if result else None,
                      "rollback_verified": fingerprint == request.baseline.fingerprint if outcome != "accepted" else None,
                      "reasoning_calls": len(calls), "metrics_records": len(metrics),
                      "accepted_manifest_count": len(accepted),
                      "actual_model": None, "tokens": None, "live_qualification": False}
            temporary = output / "status.tmp"
            temporary.write_text(json.dumps(status, indent=2), encoding="utf-8")
            temporary.replace(output / "status.json")
            print(json.dumps(status))
        return exit_code

    def _inputs(self, request: V2CampaignRequest, args: argparse.Namespace) -> V2LeafInputs:
        output = request.journal.root.parent
        runtime_path = Path(args.runtime)
        runtime_bytes = runtime_path.read_bytes()
        runtime = tomllib.loads(runtime_bytes.decode("utf-8"))
        pi_prefix = Policy.strings(runtime.get("pi_prefix", []))
        verify_prefix = Policy.strings(runtime.get("verify_prefix", []))
        if (runtime.get("confirmed_shared_bridge") is not True or runtime.get("provider") != "rackai"
                or runtime.get("model") != "maxi-brain" or not pi_prefix or not verify_prefix):
            raise EngineeringError("Live V2 smoke requires isolated Maxi-Brain via RackAI Shared Bridge")
        executable, extension, digest = (runtime.get("pi", "pi"), runtime["provider_extension"],
                                         runtime["provider_extension_sha256"])
        if any(not isinstance(value, str) or not value.strip() for value in (executable, extension, digest)):
            raise EngineeringError("V2 smoke runtime requires executable and approved extension identifiers")
        agent, working = Path(runtime["agent_dir"]), Path(args.pi_working_directory)
        self._paths((runtime_path, agent, working, Path(extension)), output)
        if not agent.is_dir() or not working.is_dir() or not Path(extension).is_file():
            raise EngineeringError("V2 smoke runtime paths have incorrect types")
        config = PiConfig(executable, "rackai", "maxi-brain", request.policy.timeout, agent, pi_prefix,
                          provider_extension=extension, provider_extension_sha256=digest)
        settings = V2PiSettings(config, request.journal, working, True, request.policy.limits)
        verifier = Composition().v2_smoke_verifier(config, (verify_prefix, request.policy.timeout))
        (output / "runtime.json").write_text(json.dumps({
            "runtime_sha256": hashlib.sha256(runtime_bytes).hexdigest(),
            "provider": config.provider, "configured_model": config.model,
            "provider_extension_sha256": digest, "wrapper_isolation_independently_verified": False
        }, indent=2), encoding="utf-8")
        jobs = Path(runtime["verification_jobs_root"]) if "verification_jobs_root" in runtime else None
        if jobs is not None:
            self._jobs_root(jobs, output)
        return V2LeafInputs(self.no_fallback, verifier, pi_settings=settings, verification_jobs_root=jobs)

    def _paths(self, paths: tuple[Path, ...], output: Path) -> None:
        checkout = Path(__file__).resolve().parents[1]
        for path in paths:
            if (not path.is_absolute() or path.resolve(strict=True) != path
                    or any(path.is_relative_to(root) or root.is_relative_to(path)
                           for root in (checkout, output))):
                raise EngineeringError("V2 smoke runtime paths must be canonical and external")
        for index, path in enumerate(paths):
            if any(path.is_relative_to(other) or other.is_relative_to(path) for other in paths[index + 1:]):
                raise EngineeringError("V2 smoke runtime paths must be mutually isolated")

    def _jobs_root(self, jobs: Path, output: Path) -> None:
        checkout = Path(__file__).resolve().parents[1]
        if (not jobs.is_absolute() or not jobs.is_dir() or jobs.resolve() != jobs or jobs.name != "jobs"
                or any(jobs.is_relative_to(root) or root.is_relative_to(jobs) for root in (checkout, output))):
            raise EngineeringError("V2 verification jobs root must be canonical and external")

    def no_fallback(self, commission: V2Commission) -> str:
        raise EngineeringError("V2 live smoke forbids fallback: " + commission.kind.value)
