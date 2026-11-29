# Four-role smoke assignment

A tiny Python formatting project with an existing Protocol, one implementation and a consumer.
The task requires a second implementation using the same interface, and tests for both.

From Hephaestus root, with the development venv active:

    python scripts/create_demo.py /tmp/hephaestus-smoke-repo
    python -m pytest -q /tmp/hephaestus-smoke-repo/tests

The second command is optional and should be run from the smoke repository directory instead
if Python cannot resolve the target project's src package from Hephaestus.

Create an operator-owned runtime config from examples/runtime.toml, as described in
docs/DEPLOYMENT.md. Then, from Hephaestus root:

    hephaestus run --repository /tmp/hephaestus-smoke-repo \
      --revision HEAD --task examples/smoke/task.md \
      --policy examples/smoke/policy.toml --runtime /path/to/runtime.toml \
      --output /tmp/hephaestus-smoke-run

The verifier's python command should resolve to the Hephaestus development venv (or equivalent
trusted Python with pytest). On a disposable trusted local test only, the operator may explicitly
add --allow-unsandboxed after reviewing the deployment warnings. Never reuse that option
for production or unknown candidate code.

Expected: original UpperFormatter still works; LowerFormatter is introduced with the same
Protocol, injected through Report; old tests unchanged; new tests start red and end green;
the independent reviewer receives the actual diff; accepted-manifest only exists when all gates
pass. Inspect status.json and every verification/role artifact. Do not copy candidate files back
until accepted and independently inspected. New runs must use a new output directory.
