from contextlib import AbstractContextManager
from pathlib import Path
from typing import Protocol

from hephaestus.data_classes.verification.v2_verification_view_request import (
    V2VerificationViewRequest,
)


class VerificationViewPort(Protocol):
    def open(self, request: V2VerificationViewRequest) -> AbstractContextManager[Path]: ...
