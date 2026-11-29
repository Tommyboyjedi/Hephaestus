# Add lowercase formatting

Add LowerFormatter in src/demo/services/lower_formatter.py implementing the existing Formatter
Protocol in src/demo/interfaces/formatter.py. Return Python str.lower() for empty strings,
Unicode and ordinary input. Existing UpperFormatter and Report behaviour must remain unchanged.
Report in src/demo/services/report.py must consume the same abstraction. No new dependencies,
existing test modifications, verification changes or separate abstraction.
Add tests/services/test_lower_formatter.py containing class TestLowerFormatter with typed test
methods. To obtain an assertion failure on the baseline, use importlib.util.find_spec on
"src.demo.services.lower_formatter", assert it exists, then import the class inside the test.
Do not cause a collection/import failure. Test substitution through Report with both formatters.

The architect must include a complete architecture_manifest extending the existing architecture.json
with LowerFormatter registered against interfaces.formatter.Formatter and its existing consumer
services.report.Report. The original bindings and tests must be retained. Do not list architecture.json
in source_paths: the controller applies the architect's proposed manifest after commissioning.
