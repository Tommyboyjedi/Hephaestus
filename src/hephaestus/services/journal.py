import json
from dataclasses import asdict
from pathlib import Path

from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.data_classes.reports.blocker import Blocker
from hephaestus.exceptions.engineering_error import EngineeringError


class Journal:
    def __init__(self, root: Path, limits: EngineeringLimits) -> None:
        self.root = root
        self.limits = limits
        self.index = 0

    def record(self, name: str, serialized: str) -> Path:
        self.index += 1
        path = self.root / f"{self.index:03d}-{name}.json"
        path.write_text(serialized, encoding="utf-8")
        return path

    def verification_logs(self, count: int) -> tuple[str, ...]:
        paths = sorted(self.root.glob("*-verification.json"),
                       key=lambda path: int(path.name.split("-", 1)[0]))[-count:]
        logs = tuple(path.read_text() for path in paths)
        if len(paths) != count or sum(len(log) for log in logs) > self.limits.review_chars:
            raise EngineeringError("Verification evidence missing or exceeds review budget")
        return logs

    def record_escalation(self, details: Blocker) -> None:
        serialized = json.dumps({**asdict(details), "target": "operator",
                                 "action": "resolve and commission a new run"}, indent=2)
        self.record("escalation", serialized)
        (self.root / "escalation.json").write_text(serialized)

    def has_escalation(self) -> bool:
        return (self.root / "escalation.json").exists()
