import json
import os
import signal
import subprocess
from dataclasses import dataclass
from pathlib import Path

from .domain import Assignment, CommandResult, EngineeringError
from .prompts import COMMON, ROLES


@dataclass(frozen=True)
class ProcessSpec:
    argv: tuple[str, ...]
    cwd: Path
    timeout: int
    stdin: str = ""


def execute(spec: ProcessSpec) -> CommandResult:
    process = subprocess.Popen(spec.argv, cwd=spec.cwd, text=True, stdin=subprocess.PIPE,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               start_new_session=True)
    try:
        stdout, stderr = process.communicate(spec.stdin, timeout=spec.timeout)
    except BaseException:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.communicate()
        raise
    return CommandResult(process.returncode, stdout + ("\n" + stderr if stderr else ""))


@dataclass(frozen=True)
class PiConfig:
    executable: str
    provider: str
    model: str
    timeout: int
    agent_dir: Path
    prefix: tuple[str, ...] = ()


class PiAgent:
    def __init__(self, config: PiConfig) -> None:
        self.config = config

    def execute(self, assignment: Assignment) -> dict[str, object]:
        c = self.config
        system = COMMON + "\n\n" + ROLES[assignment.role]
        assignment.artifact.with_suffix(".system").write_text(system, encoding="utf-8")
        command = (*c.prefix, c.executable, "--print", "--mode", "text", "--no-session",
                   "--no-extensions", "--no-skills", "--no-prompt-templates",
                   "--no-context-files", "--agent-dir", str(c.agent_dir),
                   "--provider", c.provider, "--model", c.model,
                   "--system-prompt", system, "--tools", "read,grep,find,ls",
                   "Follow the engineering assignment supplied through stdin.")
        process = subprocess.Popen(command, cwd=assignment.workspace, text=True,
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, start_new_session=True)
        try:
            stdout, stderr = process.communicate(assignment.prompt, timeout=c.timeout)
        except BaseException:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.communicate()
            raise
        assignment.artifact.write_text(stdout, encoding="utf-8")
        assignment.artifact.with_suffix(".stderr").write_text(stderr, encoding="utf-8")
        if process.returncode:
            raise EngineeringError("PI failed for " + assignment.role.value)
        try:
            result = json.loads(stdout)
        except json.JSONDecodeError as error:
            raise EngineeringError("PI did not return strict JSON") from error
        if not isinstance(result, dict):
            raise EngineeringError("PI returned a nonobject")
        return result


class LocalVerifier:
    def __init__(self, config: tuple[tuple[str, ...], int]) -> None:
        self.prefix, self.timeout = config

    def execute(self, command: tuple[str, ...], workspace: Path) -> CommandResult:
        return execute(ProcessSpec((*self.prefix, *command), workspace, self.timeout))
