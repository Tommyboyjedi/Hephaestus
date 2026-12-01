from dataclasses import dataclass


@dataclass(frozen=True)
class V2RecoveryPolicy:
    test_failures: int = 2
    implementation_failures: int = 2
    events: int = 128
    source_refactors: int = 6
    test_refactors: int = 6
