"""Prepare or explicitly execute the original pinned Hephaestus V2 benchmark."""

import argparse
import hashlib
import inspect
import io
import json
import subprocess
import sys
import tarfile
import tomllib
from pathlib import Path
from time import monotonic

from hephaestus.configuration.pi_config import PiConfig
from hephaestus.configuration.policy import Policy
from hephaestus.configuration.v2_pi_settings import V2PiSettings
from hephaestus.data_classes.architecture.v2_symbol_declaration import V2SymbolDeclaration
from hephaestus.data_classes.engineering.v2_campaign_request import V2CampaignRequest
from hephaestus.data_classes.engineering.v2_commission import V2Commission
from hephaestus.data_classes.engineering.v2_leaf_inputs import V2LeafInputs
from hephaestus.data_classes.engineering.v2_work_target import V2WorkTarget
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.factories.composition import Composition


class RunV2Smoke:
    @staticmethod
    def main() -> int:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--revision", required=True)
        parser.add_argument("--output", required=True, type=Path)
        parser.add_argument("--runtime", type=Path)
        parser.add_argument("--pi-working-directory", type=Path)
        parser.add_argument("--execute-live", action="store_true")
        args = parser.parse_args()
        try:
            return RunV2Smoke().run(args)
        except (EngineeringError, OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
            print(json.dumps({"status": "blocked", "diagnostic": str(error)}), file=sys.stderr)
            return 2

    def run(self, args: argparse.Namespace) -> int:
        checkout = Path(__file__).resolve().parents[1]
        output = args.output.resolve()
        revision, tree = self.pin(checkout, args.revision)
        if output.is_relative_to(checkout) or output.exists():
            raise EngineeringError("V2 smoke output must be new and outside the checkout")
        if args.execute_live:
            if args.runtime is None or args.pi_working_directory is None:
                raise EngineeringError("Live V2 smoke requires runtime and isolated PI working directory")
            if not Path(inspect.getfile(Composition)).resolve().is_relative_to(checkout / "src"):
                raise EngineeringError("Live V2 smoke requires the pinned checkout's editable installation")
            subprocess.run(("git", "diff", "--quiet", revision, "--", "src", "scripts", "pyproject.toml"),
                           cwd=checkout, check=True)
        output.mkdir()
        archive = subprocess.run(("git", "archive", tree), cwd=checkout, check=True, capture_output=True)
        with tarfile.open(fileobj=io.BytesIO(archive.stdout)) as fixture:
            fixture.extractall(output / "fixture", filter="data")
        request = self.request(output)
        (output / "run.json").write_text(json.dumps({
            "revision": revision, "fixture_tree": tree, "baseline": request.baseline.fingerprint,
            "task_sha256": hashlib.sha256(request.task.encode()).hexdigest(),
            "policy_sha256": hashlib.sha256((output / "fixture/policy.toml").read_bytes()).hexdigest(),
            "live_requested": args.execute_live}, indent=2))
        if not args.execute_live:
            print(json.dumps({"status": "prepared", "output": str(output)}))
            return 0
        return self.execute(request, args)

    def pin(self, checkout: Path, revision: str) -> tuple[str, str]:
        actual = subprocess.check_output(("git", "rev-parse", "HEAD"), cwd=checkout, text=True).strip()
        tree = subprocess.check_output(("git", "rev-parse", "HEAD:examples/smoke"),
                                       cwd=checkout, text=True).strip()
        if revision != actual or tree != "9d00fba71b5ce7ae4add3b5efae20208dea12efc":
            raise EngineeringError("V2 smoke requires exact revision and original fixture tree")
        return actual, tree

    def request(self, output: Path) -> V2CampaignRequest:
        fixture = output / "fixture"
        candidate, evidence = fixture / "project", output / "journal"
        evidence.mkdir()
        composition = Composition()
        policy = Policy.load(fixture / "policy.toml")
        return V2CampaignRequest(candidate, composition.journal_factory(evidence), policy,
            composition.inventory.scan(candidate), (fixture / "task.md").read_text(encoding="utf-8"),
            "src/demo", ".", (V2WorkTarget(policy.source[0], policy.tests[0]),), (),
            (V2SymbolDeclaration("src/demo/services/report.py", "Report", ("render",)),
             V2SymbolDeclaration("src/demo/services/upper_formatter.py", "UpperFormatter", ("format",))),
            all_behaviours_to_single_target=True)

    def execute(self, request: V2CampaignRequest, args: argparse.Namespace) -> int:
        runtime = tomllib.loads(args.runtime.read_text(encoding="utf-8"))
        pi_prefix = Policy.strings(runtime.get("pi_prefix", []))
        verify_prefix = Policy.strings(runtime.get("verify_prefix", []))
        if (runtime.get("confirmed_shared_bridge") is not True or runtime.get("provider") != "rackai"
                or runtime.get("model") != "maxi-brain" or not pi_prefix or not verify_prefix):
            raise EngineeringError("Live V2 smoke requires isolated Maxi-Brain via RackAI Shared Bridge")
        config = PiConfig(runtime.get("pi", "pi"), "rackai", "maxi-brain", request.policy.timeout,
                          Path(runtime["agent_dir"]).resolve(strict=True), pi_prefix,
                          provider_extension=runtime["provider_extension"],
                          provider_extension_sha256=runtime["provider_extension_sha256"])
        settings = V2PiSettings(config, request.journal, args.pi_working_directory.resolve(strict=True),
                                True, request.policy.limits)
        composition = Composition()
        started = monotonic()
        result = composition.run_v2_campaign(request, V2LeafInputs(self.no_fallback,
            composition.v2_verifier((verify_prefix, request.policy.timeout)), pi_settings=settings))
        status = {"status": "accepted" if result.accepted else "blocked",
                  "diagnostic": result.diagnostic, "elapsed_seconds": monotonic() - started,
                  "manifest": result.manifest.fingerprint, "packages": len(result.packages),
                  "actual_model": None, "tokens": None, "live_qualification": False}
        (request.journal.root.parent / "status.json").write_text(json.dumps(status, indent=2))
        print(json.dumps(status))
        return 0 if result.accepted else 1

    def no_fallback(self, commission: V2Commission) -> str:
        raise EngineeringError("V2 live smoke forbids fallback: " + commission.kind.value)


if __name__ == "__main__":
    raise SystemExit(RunV2Smoke.main())
