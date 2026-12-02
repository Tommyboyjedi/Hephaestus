from dataclasses import dataclass


@dataclass(frozen=True)
class V2TestCaseEvidence:
    selector: str
    status: str
    detail: str = ""
