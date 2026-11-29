# Add lowercase formatting

Add a LowerFormatter to src/formatting.py implementing the existing Formatter Protocol.
It must return Python str.lower() of the input, including empty strings and Unicode.
Existing UpperFormatter and Report behaviour must remain unchanged.
Report must consume the same Formatter abstraction, not inspect concrete implementation types.
Do not add dependencies, change any existing test, change verification settings, or introduce
a separate formatting abstraction. Add regression tests using Report with LowerFormatter and
UpperFormatter. To obtain an assertion failure on the baseline, a new test can access
LowerFormatter through getattr(formatting, "LowerFormatter", None), assert it exists, then
exercise substitution through Report. Do not cause a collection/import failure.
