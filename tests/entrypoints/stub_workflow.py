from hephaestus.data_classes.engineering.job import Job


class StubWorkflow:
    def __init__(self, result: str) -> None:
        self.result = result
        self.job: Job | None = None

    def run(self, job: Job) -> str:
        self.job = job
        return self.result
