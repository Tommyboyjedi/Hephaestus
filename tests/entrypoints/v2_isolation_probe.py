"""Run the pinned original task with offline reasoning and the real verification wrapper."""

import argparse
import json
import sys
import tomllib
from pathlib import Path

from hephaestus.adapters.local_verifier import LocalVerifier
from hephaestus.adapters.subprocess_runner import SubprocessRunner
from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.engineering.v2_leaf_inputs import V2LeafInputs
from hephaestus.factories.composition import Composition
from tests.controllers.v2_smoke_reasoning import V2SmokeReasoning


class V2IsolationProbe:
    @staticmethod
    def main() -> int:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--revision", required=True)
        parser.add_argument("--runtime", required=True, type=Path)
        parser.add_argument("--output", required=True, type=Path)
        args = parser.parse_args()
        return V2IsolationProbe().run(args)

    def run(self, args: argparse.Namespace) -> int:
        checkout = Path(__file__).resolve().parents[2]
        sys.path.insert(0, str(checkout / "scripts"))
        from run_v2_smoke import RunV2Smoke
        from v2_smoke_pin import V2SmokePin

        revision, tree = V2SmokePin().pin(checkout, args.revision)
        output = args.output.resolve()
        runtime = tomllib.loads(args.runtime.read_text(encoding="utf-8"))
        jobs = Path(runtime["verification_jobs_root"])
        prefix = Policy.strings(runtime["verify_prefix"])
        if (not prefix or not jobs.is_absolute() or jobs.resolve(strict=True) != jobs
                or jobs.name != "jobs" or not jobs.is_dir()
                or output.exists() or output.is_relative_to(checkout)
                or jobs.is_relative_to(checkout) or checkout.is_relative_to(jobs)
                or output.is_relative_to(jobs) or jobs.is_relative_to(output)):
            raise ValueError("Offline wrapper probe requires fresh external evidence and an explicit jobs root")
        output.mkdir()
        V2SmokePin().export(checkout, (tree, output / "fixture"))
        request = RunV2Smoke().request(output)
        provider = V2SmokeReasoning("smoke_success")
        verifier = LocalVerifier((prefix, request.policy.timeout), SubprocessRunner())
        result = Composition().run_v2_campaign(request, V2LeafInputs(
            provider.reply, verifier, verification_jobs_root=jobs))
        journal = request.journal.root
        cases = tuple(json.loads(path.read_text())["assessment"]["code"]
                      for path in journal.rglob("*-v2-pytest.json"))
        purposes = ("v2-integrated-quality", "v2-pytest", "v2-static-check", "v2-import-normalization")
        observed = tuple(purpose for purpose in purposes if any(journal.rglob("*-" + purpose + ".json")))
        pi_records = tuple(journal.rglob("*-v2-pi-invocation.json"))
        passed = result.accepted and observed == purposes and 0 in cases and 1 in cases and not pi_records
        record = {"status": "offline_wrapper_pass" if passed else "offline_wrapper_failed",
                  "revision": revision, "fixture_tree": tree, "observed": observed,
                  "pytest_exit_codes": cases, "diagnostic": result.diagnostic,
                  "candidate_manifest": result.manifest.fingerprint,
                  "pi_invocations": len(pi_records), "live_qualification": False}
        (output / "probe.json").write_text(json.dumps(record, indent=2))
        print(json.dumps(record))
        return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(V2IsolationProbe.main())
