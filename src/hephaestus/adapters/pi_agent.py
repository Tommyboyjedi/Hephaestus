from hephaestus.configuration.pi_config import PiConfig
from hephaestus.data_classes.engineering.assignment import Assignment
from hephaestus.data_classes.engineering.pi_services import PiServices
from hephaestus.data_classes.reports.role_response import RoleResponse
from hephaestus.data_classes.verification.process_spec import ProcessSpec
from hephaestus.exceptions.engineering_error import EngineeringError


class PiAgent:
    def __init__(self, config: PiConfig, services: PiServices) -> None:
        self.config = config
        self.services = services

    def execute(self, assignment: Assignment) -> RoleResponse:
        c = self.config
        system = self.services.prompts.system_prompt(assignment.role, assignment.phase)
        assignment.artifact.with_suffix(".system").write_text(system, encoding="utf-8")
        command = (
            *c.prefix, c.executable, "--print", "--mode", "text", "--no-session",
            "--no-extensions", "--no-mcp", "--no-skills", "--no-prompt-templates",
            "--no-context-files", "--agent-dir", str(c.agent_dir),
            "--provider", c.provider, "--model", c.model,
            "--system-prompt", system, "--tools", "read,grep,find,ls",
            "Follow the engineering assignment supplied through stdin.",
        )
        result = self.services.runner.execute(ProcessSpec(
            command, assignment.workspace, c.timeout, assignment.prompt,
        ))
        assignment.artifact.write_text(result.stdout, encoding="utf-8")
        assignment.artifact.with_suffix(".stderr").write_text(result.stderr, encoding="utf-8")
        if result.code:
            raise EngineeringError("PI failed for " + assignment.role.value)
        return self.services.codec.decode(result.stdout)
