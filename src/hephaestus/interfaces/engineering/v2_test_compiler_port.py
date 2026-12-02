from typing import Protocol

from hephaestus.data_classes.engineering.v2_rendered_tests import V2RenderedTests
from hephaestus.data_classes.engineering.v2_test_rejection import V2TestRejection
from hephaestus.data_classes.engineering.v2_test_render_request import V2TestRenderRequest


class V2TestCompilerPort(Protocol):
    def compile(self, request: V2TestRenderRequest) -> V2RenderedTests: ...
    def propose(self, request: V2TestRenderRequest) -> V2RenderedTests | V2TestRejection: ...
