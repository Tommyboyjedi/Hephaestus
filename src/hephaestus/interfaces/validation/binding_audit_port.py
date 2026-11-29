from typing import Protocol

from hephaestus.data_classes.architecture.binding import Binding
from hephaestus.data_classes.architecture.source_index import SourceIndex
from hephaestus.data_classes.architecture.value_exception import ValueException


class BindingAuditPort(Protocol):
    def check(self, binding: Binding, source: SourceIndex) -> tuple[str, ...]: ...
    def exception_valid(self, entry: ValueException, source: SourceIndex) -> bool: ...
