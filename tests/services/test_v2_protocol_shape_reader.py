import pytest

from hephaestus.exceptions.engineering_error import EngineeringError
from hephaestus.services.v2_protocol_shape_reader import V2ProtocolShapeReader


class TestV2ProtocolShapeReader:
    def test_typed_builtin_signatures(self) -> None:
        source = ("class Service(Protocol):\n"
                  "    def calculate(self, values: tuple[int, ...], flag: bool) -> int | None: ...\n"
                  "    def reset(self) -> None: ...\n")
        result = V2ProtocolShapeReader().extract(source, "Service")
        assert result.methods == ("calculate", "reset")
        assert result.signatures == (
            "def calculate(self, values: tuple[int, ...], flag: bool) -> int | None:",
            "def reset(self) -> None:",
        )

    @pytest.mark.parametrize("source", [
        "class Service:\n    def run(self) -> None: ...",
        "class Service(Protocol):\n    pass",
        "class Service(Protocol):\n    async def run(self) -> None: ...",
        "class Service(Protocol):\n    def run(self, value) -> None: ...",
        "class Service(Protocol):\n    def run(self, value: int = 0) -> None: ...",
        "class Service(Protocol):\n    def run(self, value: DomainType) -> None: ...",
        "class Service(Protocol):\n    def run(self, value: dict[str, int]) -> None: ...",
        "class Service(Protocol):\n    def run(self, value: int, b: int, c: int) -> None: ...",
        "class Service(Protocol):\n    @property\n    def run(self) -> None: ...",
        "class Service(Protocol):\n    def run(self) -> None: ...\n    def run(self) -> None: ...",
    ])
    def test_unsupported_signatures_fail_closed(self, source: str) -> None:
        with pytest.raises(EngineeringError):
            V2ProtocolShapeReader().extract(source, "Service")
