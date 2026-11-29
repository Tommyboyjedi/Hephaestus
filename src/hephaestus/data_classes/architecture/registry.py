from __future__ import annotations

from dataclasses import dataclass

from hephaestus.data_classes.architecture.binding import Binding
from hephaestus.data_classes.architecture.value_exception import ValueException


@dataclass(frozen=True)
class Registry:
    bindings: tuple[Binding, ...]
    exceptions: tuple[ValueException, ...]
