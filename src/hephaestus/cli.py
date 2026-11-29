import argparse
import json
import sys
import tomllib
from pathlib import Path

from .adapters import LocalVerifier, PiAgent, PiConfig
from .domain import EngineeringError
from .policy import Policy, strings
from .workflow import EngineeringTeam, Job, Workflow


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="hephaestus")
    sub = root.add_subparsers(dest="action", required=True)
    run = sub.add_parser("run")
    for option in ("repository", "revision", "task", "policy", "runtime", "output"):
        run.add_argument("--" + option, required=True)
    run.add_argument("--allow-unsandboxed", action="store_true",
                     help="Development only: acknowledge local code execution risk")
    return root


def main() -> int:
    args = parser().parse_args()
    try:
        policy = Policy.load(Path(args.policy))
        runtime = tomllib.loads(Path(args.runtime).read_text())
        pi_prefix = strings(runtime.get("pi_prefix", []))
        verify_prefix = strings(runtime.get("verify_prefix", []))
        if not args.allow_unsandboxed and (not pi_prefix or not verify_prefix):
            raise EngineeringError("Explicit isolation wrappers are required; see deployment docs")
        if runtime.get("confirmed_shared_bridge") is not True:
            raise EngineeringError("Operator must confirm PI provider is routed via Shared Bridge")
        provider, model = runtime["provider"], runtime["model"]
        if not isinstance(provider, str) or not isinstance(model, str) or not provider or not model:
            raise EngineeringError("Explicit provider and model identifiers required")
        directory = Path(runtime["agent_dir"]).expanduser().resolve(strict=True)
        if not directory.is_dir():
            raise EngineeringError("PI agent directory is not a directory")
        agent = PiAgent(PiConfig(runtime.get("pi", "pi"), provider, model,
                                 policy.timeout, directory, pi_prefix))
        verifier = LocalVerifier((verify_prefix, policy.timeout))
        job = Job(Path(args.repository).resolve(), args.revision, Path(args.task).read_text(),
                  Path(args.output).resolve(), policy)
        outcome = Workflow(EngineeringTeam(agent, verifier)).run(job)
        print(json.dumps({"status": outcome, "output": str(job.output)}))
        return 0 if outcome == "accepted" else 1
    except (OSError, ValueError, KeyError, EngineeringError) as error:
        print(json.dumps({"status": "blocked", "error": str(error)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
