import json
import math

from hephaestus.configuration.engineering_limits import EngineeringLimits
from hephaestus.data_classes.engineering.v2_literal import V2Literal
from hephaestus.data_classes.engineering.v2_wire_object import V2WireObject
from hephaestus.exceptions.engineering_error import EngineeringError


class V2WireReader:
    def __init__(self, limits: EngineeringLimits) -> None:
        self.limits = limits

    def parse(self, text: str) -> object:
        if not text.strip() or len(text.encode()) > self.limits.review_chars:
            raise EngineeringError("V2 reasoning reply is empty or oversized")
        try:
            result: object = json.loads(text, object_pairs_hook=self._object)
        except (ValueError, RecursionError) as error:
            raise EngineeringError("Invalid V2 reasoning JSON: " + str(error)) from error
        return result

    def fields(self, value: object, names: tuple[str, ...]) -> tuple[object, ...]:
        if not isinstance(value, V2WireObject) or {key for key, _ in value.pairs} != set(names):
            raise EngineeringError("V2 reply requires exactly these fields: " + ", ".join(names))
        return tuple(next(item for key, item in value.pairs if key == name) for name in names)

    def text(self, value: object) -> str:
        if not isinstance(value, str) or not value.strip() or len(value.encode()) > self.limits.file_bytes:
            raise EngineeringError("V2 field requires nonempty bounded text")
        return value

    def array(self, value: object) -> tuple[object, ...]:
        if not isinstance(value, list) or len(value) > self.limits.behaviour_steps:
            raise EngineeringError("V2 field requires a bounded JSON array")
        return tuple(value)

    def literal(self, value: object) -> V2Literal:
        if value is None or isinstance(value, (str, bool, int)):
            return value
        if isinstance(value, float) and math.isfinite(value):
            return value
        raise EngineeringError("V2 scalar requires a finite JSON literal")

    def boolean(self, value: object) -> bool:
        if not isinstance(value, bool):
            raise EngineeringError("V2 assessment requires a JSON boolean")
        return value

    def _object(self, pairs: list[tuple[str, object]]) -> V2WireObject:
        if len({key for key, _ in pairs}) != len(pairs):
            raise EngineeringError("Duplicate V2 JSON field")
        return V2WireObject(tuple(pairs))
