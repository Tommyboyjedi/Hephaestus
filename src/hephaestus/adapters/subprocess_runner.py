import os
import signal
import subprocess

from hephaestus.data_classes.verification.process_output import ProcessOutput
from hephaestus.data_classes.verification.process_spec import ProcessSpec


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
