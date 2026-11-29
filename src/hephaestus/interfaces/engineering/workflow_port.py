from typing import Protocol

from hephaestus.data_classes.engineering.job import Job


class WorkflowPort(Protocol):
    def run(self, job: Job) -> str: ...
