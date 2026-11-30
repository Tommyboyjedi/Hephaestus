from dataclasses import replace
from subprocess import TimeoutExpired

from hephaestus.configuration.invocation_prompt import InvocationPrompt
from hephaestus.configuration.pi_config import PiConfig
from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.engineering.pi_services import PiServices
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.data_classes.repository.repository_context import RepositoryContext
from hephaestus.data_classes.verification.process_spec import ProcessSpec
from hephaestus.exceptions.engineering_error import EngineeringError


class PiAgent:
    def __init__(self, config: PiConfig, services: PiServices) -> None:
        self.config = config
        self.services = services

    def execute(self, assignment: Assignment) -> RoleResponse:
        context = self.services.context.collect(assignment.workspace)
        original = assignment
        for attempt in range(self.config.invocation_attempts):
            try:
                return self._execute(assignment, context)
            except (EngineeringError, TimeoutExpired) as error:
                failed = assignment.artifact.with_suffix(f".attempt-{attempt + 1}.failure")
                failed.write_text(str(error), encoding="utf-8")
                for suffix in (".raw", ".stderr", ".invocation", ".system"):
                    path = assignment.artifact.with_suffix(suffix)
                    if path.exists():
                        path.with_suffix(f".attempt-{attempt + 1}{suffix}").write_bytes(path.read_bytes())
                if attempt + 1 == self.config.invocation_attempts:
                    raise
                assignment = replace(original, prompt=original.prompt + "\n\n" + InvocationPrompt().retry
                                     + "\nFailure diagnostic: " + str(error))
        raise EngineeringError("Invalid PI invocation attempt budget")

    def _execute(self, assignment: Assignment, context: RepositoryContext) -> RoleResponse:
        c = self.config
        extension = self.services.extension.arguments(c)
        instructions = InvocationPrompt()
        system = self.services.prompts.system_prompt(assignment.role, assignment.phase) + "\n\n" + instructions.final
        tools = ("--no-tools",) if context.complete else ("--tools", "read,grep,find,ls")
        prompt = assignment.prompt + "\n\n" + (instructions.complete if context.complete else instructions.exploratory)
        if context.complete:
            prompt += "\n" + context.text
        assignment.artifact.with_suffix(".invocation").write_text(prompt, encoding="utf-8")
        assignment.artifact.with_suffix(".system").write_text(system, encoding="utf-8")
        command = (
            *c.prefix, c.executable, "--print", "--mode", "text", "--no-session",
            "--no-extensions", *extension, "--no-mcp", "--no-skills", "--no-prompt-templates",
            "--no-context-files", "--agent-dir", str(c.agent_dir),
            "--provider", c.provider, "--model", c.model,
            "--system-prompt", system, *tools,
            "Follow the engineering assignment supplied through stdin.",
        )
        result = self.services.runner.execute(ProcessSpec(
            command, assignment.workspace, c.timeout, prompt,
        ))
        assignment.artifact.write_text(result.stdout, encoding="utf-8")
        assignment.artifact.with_suffix(".stderr").write_text(result.stderr, encoding="utf-8")
        if result.code:
            raise EngineeringError("PI failed for " + assignment.role.value)
        return self.services.codec.decode(result.stdout)
