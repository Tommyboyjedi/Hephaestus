"""Prepare or explicitly execute the original pinned Hephaestus V2 benchmark."""

import argparse
import hashlib
import inspect
import json
import subprocess
import sys
from pathlib import Path

from v2_smoke_execution import V2SmokeExecution
from v2_smoke_pin import V2SmokePin

from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.architecture.v2_symbol_declaration import V2SymbolDeclaration
from hephaestus.data_classes.engineering.v2_campaign_request import V2CampaignRequest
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
        revision, tree = V2SmokePin().pin(checkout, args.revision)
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
        V2SmokePin().export(checkout, (tree, output / "fixture"))
        request = self.request(output)
        (output / "run.json").write_text(json.dumps({
            "revision": revision, "fixture_tree": tree, "baseline": request.baseline.fingerprint,
            "task_sha256": hashlib.sha256(request.task.encode()).hexdigest(),
            "policy_sha256": hashlib.sha256((output / "fixture/policy.toml").read_bytes()).hexdigest(),
            "live_requested": args.execute_live}, indent=2))
        if not args.execute_live:
            print(json.dumps({"status": "prepared", "output": str(output)}))
            return 0
        return V2SmokeExecution().run(request, args)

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


if __name__ == "__main__":
    raise SystemExit(RunV2Smoke.main())
