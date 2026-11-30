import json
from dataclasses import replace
from math import ceil
from pathlib import Path
from subprocess import TimeoutExpired
from time import monotonic

from hephaestus.configuration.invocation_prompt import InvocationPrompt
from hephaestus.configuration.pi_config import PiConfig
from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.engineering.invocation_frame import InvocationFrame
from hephaestus.data_classes.engineering.pi_services import PiServices
from hephaestus.data_classes.reports.context_request import ContextRequest
from hephaestus.data_classes.reports.rejected_report import RejectedReport
from hephaestus.data_classes.reports.review import Review
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.data_classes.verification.process_spec import ProcessSpec
from hephaestus.enums.role import Role
from hephaestus.exceptions.engineering_error import EngineeringError


class PiAgent:
    def __init__(self, config: PiConfig, services: PiServices) -> None:
        self.config = config
        self.services = services

    def execute(self, assignment: Assignment) -> RoleResponse:
        context = self.services.context.collect(assignment.workspace, assignment.context_hint)
        original = assignment
        for attempt in range(self.config.invocation_attempts):
            deadline = monotonic() + self.config.timeout
            try:
                while True:
                    remaining = ceil(deadline - monotonic())
                    if remaining <= 0:
                        raise EngineeringError("PI assignment deadline exhausted")
                    response = self._execute(assignment, InvocationFrame(context, remaining))
                    if isinstance(response, RejectedReport):
                        if assignment.controller_correction:
                            return response
                        raise EngineeringError(response.diagnostic)
                    if not isinstance(response, ContextRequest):
                        return response
                    self._preserve(assignment.artifact, f"context-{attempt + 1}-{context.requests + 1}")
                    context = self.services.context.expand(context, response)
            except (EngineeringError, TimeoutExpired) as error:
                failed = assignment.artifact.with_suffix(f".attempt-{attempt + 1}.failure")
                failed.write_text(str(error), encoding="utf-8")
                self._preserve(assignment.artifact, f"attempt-{attempt + 1}")
                if attempt + 1 == self.config.invocation_attempts:
                    raise
                assignment = replace(original, prompt=original.prompt + "\n\n" + InvocationPrompt().retry
                                     + "\nFailure diagnostic: " + str(error))
        raise EngineeringError("Invalid PI invocation attempt budget")

    def _preserve(self, artifact: Path, label: str) -> None:
        for suffix in (".raw", ".stderr", ".invocation", ".system"):
            path = artifact.with_suffix(suffix)
            if path.exists():
                path.with_suffix(f".{label}{suffix}").write_bytes(path.read_bytes())

    def _execute(self, assignment: Assignment, frame: InvocationFrame) -> RoleResponse:
        c = self.config
        extension = self.services.extension.arguments(c)
        instructions = InvocationPrompt()
        role_prompt = self.services.prompts.system_prompt(assignment.role, assignment.phase)
        system = role_prompt + "\n\n" + instructions.final
        if assignment.role == Role.ARCHITECT and assignment.phase != "consultation":
            system += "\n" + instructions.design_final
        prompt = assignment.prompt.removeprefix(role_prompt + "\n\n")
        prompt += "\n\n" + instructions.context + "\n" + frame.context.text
        prompt += "\nRetrieval requests already used: " + str(frame.context.requests)
        assignment.artifact.with_suffix(".invocation").write_text(prompt, encoding="utf-8")
        assignment.artifact.with_suffix(".system").write_text(system, encoding="utf-8")
        command = (
            *c.prefix, c.executable, "--print", "--mode", "text", "--no-session",
            "--no-extensions", *extension, "--no-mcp", "--no-skills", "--no-prompt-templates",
            "--no-context-files", "--agent-dir", str(c.agent_dir),
            "--provider", c.provider, "--model", c.model,
            "--system-prompt", system, "--no-tools",
            "Follow the engineering assignment supplied through stdin.",
        )
        assignment.artifact.unlink(missing_ok=True)
        assignment.artifact.with_suffix(".stderr").unlink(missing_ok=True)
        artifact = assignment.artifact
        calls = list(artifact.parent.glob("*.call-*.metrics.json"))
        if len(calls) >= c.total_calls:
            raise EngineeringError("Total PI call budget exhausted")
        metric = artifact.with_suffix(f".call-{len(calls) + 1:04d}.metrics.json")
        metadata = {"role": assignment.role.value, "phase": assignment.phase,
                    "artifact": artifact.name, "provider": c.provider, "configured_model": c.model,
                    "context_requests": frame.context.requests, "input_bytes": len(prompt.encode()),
                    "actual_model": None, "tokens": None}
        metric.write_text(json.dumps({**metadata, "status": "started"}), encoding="utf-8")
        start = monotonic()
        status, code, output_bytes = "execution_failed", None, None
        try:
            result = self.services.runner.execute(ProcessSpec(command, assignment.workspace, frame.timeout, prompt))
            status = "process_returned"
            code, output_bytes = result.code, len(result.stdout.encode())
        finally:
            metric.write_text(json.dumps({**metadata, "status": status, "exit_code": code,
                "output_bytes": output_bytes, "elapsed_seconds": monotonic() - start}), encoding="utf-8")
        assignment.artifact.write_text(result.stdout, encoding="utf-8")
        assignment.artifact.with_suffix(".stderr").write_text(result.stderr, encoding="utf-8")
        if result.code:
            raise EngineeringError("PI failed for " + assignment.role.value)
        try:
            response = self.services.codec.decode(result.stdout)
        except EngineeringError as error:
            return RejectedReport(str(error))
        if isinstance(response, Review) and any(
                not claim.path.startswith("@") and
                (claim.path, claim.locator) not in {(path, str(offset)) for path, offset in frame.context.delivered}
                for claim in response.claims):
            return RejectedReport("Review citation references a repository page not supplied to this invocation")
        return response
