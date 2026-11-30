import argparse
import json
import sys
import tomllib
from pathlib import Path

from hephaestus.configuration.pi_config import PiConfig
from hephaestus.configuration.policy import Policy
from hephaestus.data_classes.engineering.job import Job
from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.interfaces.engineering.workflow_factory_port import WorkflowFactoryPort
from hephaestus.interfaces.engineering.workflow_port import WorkflowPort
from hephaestus.interfaces.validation.provider_extension_port import ProviderExtensionPort


class Cli:
    def __init__(self, factory: WorkflowFactoryPort, extension: ProviderExtensionPort) -> None:
        self.factory = factory
        self.extension = extension

    @staticmethod
    def parser() -> argparse.ArgumentParser:
        root = argparse.ArgumentParser(prog="hephaestus")
        sub = root.add_subparsers(dest="action", required=True)
        run = sub.add_parser("run")
        for option in ("repository", "revision", "task", "policy", "runtime", "output"):
            run.add_argument("--" + option, required=True)
        run.add_argument("--approve-normalization", action="store_true",
                         help="Requesting agent authorizes mandatory repository refactoring")
        run.add_argument("--allow-unsandboxed", action="store_true",
                         help="Development only: acknowledge local code execution risk")
        return root


    def run(self) -> int:
        args = self.parser().parse_args()
        try:
            policy = Policy.load(Path(args.policy))
            runtime = tomllib.loads(Path(args.runtime).read_text())
            pi_prefix = Policy.strings(runtime.get("pi_prefix", []))
            verify_prefix = Policy.strings(runtime.get("verify_prefix", []))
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
            name = runtime.get("provider_extension", "")
            digest = runtime.get("provider_extension_sha256", "")
            if not isinstance(name, str) or not isinstance(digest, str):
                raise EngineeringError("Provider extension and SHA256 must be strings")
            config = PiConfig(runtime.get("pi", "pi"), provider, model,
                              policy.timeout, directory, pi_prefix,
                              provider_extension=name, provider_extension_sha256=digest)
            self.extension.arguments(config)
            if name and any(Path(name).is_relative_to(Path(root).resolve())
                            for root in (args.repository, args.output)):
                raise EngineeringError("Provider extension must be outside target and output directories")
            workflow = self.factory.compose(config, (verify_prefix, policy.timeout))
            job = Job(Path(args.repository).resolve(), args.revision, Path(args.task).read_text(),
                      Path(args.output).resolve(), policy, normalization_approved=args.approve_normalization)
            outcome = self.execute_job(workflow, job)
            print(json.dumps({"status": outcome, "output": str(job.output)}))
            if outcome == "approval_required":
                return 3
            return 0 if outcome == "accepted" else 1
        except (OSError, ValueError, KeyError, EngineeringError) as error:
            print(json.dumps({"status": "blocked", "error": str(error)}), file=sys.stderr)
            return 2


    @staticmethod
    def execute_job(workflow: WorkflowPort, job: Job) -> str:
        return workflow.run(job)
