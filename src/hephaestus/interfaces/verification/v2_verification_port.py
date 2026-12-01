from typing import Protocol

from hephaestus.data_classes.verification.v2_test_run import V2TestRun
from hephaestus.data_classes.verification.v2_verification_request import V2VerificationRequest


class V2VerificationPort(Protocol):
    def pytest(self, request: V2VerificationRequest) -> V2TestRun: ...
