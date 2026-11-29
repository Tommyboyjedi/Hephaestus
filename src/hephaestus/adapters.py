"""Adapters for PI and independent verification; process execution is injected."""

import os
import signal
import subprocess
from dataclasses import dataclass
from pathlib import Path

from .domain import (
    Assignment,
    CommandResult,
    EngineeringError,
    ProcessOutput,
    ProcessRunner,
    ProcessSpec,
)
from .prompts import PromptPort
from .reports import ReportCodecPort, RoleResponse


class SubprocessRunner:
    def execute(self, spec: ProcessSpec) -> ProcessOutput:
        process = subprocess.Popen(
            spec.argv, cwd=spec.cwd, text=True, stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True,
        )
        try:
            stdout, stderr = process.communicate(spec.stdin, timeout=spec.timeout)
        except BaseException:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.communicate()
            raise
        return ProcessOutput(process.returncode, stdout, stderr)


@dataclass(frozen=True)
class PiConfig:
    executable: str
    provider: str
    model: str
    timeout: int
    agent_dir: Path
    prefix: tuple[str, ...] = ()


@dataclass(frozen=True)
class PiServices:
    runner: ProcessRunner
    codec: ReportCodecPort
    prompts: PromptPort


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


class LocalVerifier:
    def __init__(self, config: tuple[tuple[str, ...], int], runner: ProcessRunner) -> None:
        self.prefix, self.timeout = config
        self.runner = runner

    def execute(self, command: tuple[str, ...], workspace: Path) -> CommandResult:
        result = self.runner.execute(ProcessSpec((*self.prefix, *command), workspace, self.timeout))
        return CommandResult(
            result.code, result.stdout + ("\n" + result.stderr if result.stderr else ""),
        )
