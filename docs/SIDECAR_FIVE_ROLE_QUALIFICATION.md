# Sidecar five-role live qualification

**Outcome: blocked at Specificator grounding before architecture.**

## Revisions and gates

- PR #5 reviewed head `9e156b577145eea4aa12dccde76834760a14444a` passed CI. Sidecar fetched `main` and verified that merge commit `897ebf235669c2566eaba313d7970fe034ad3005` contains the exact same Git tree. The dedicated checkout ran the explicitly commissioned head. [CI run](https://github.com/Tommyboyjedi/Hephaestus/actions/runs/46413376464)
- Both on-host gate scripts exited 0. Ruff, strict mypy, and Gitleaks passed. **355 tests passed at 94.52% branch-inclusive coverage.**
- The unchanged smoke fixture at `d5b6c501ff2968ac44c5ac6672ec630266524f7e` ran in a fresh output directory with the existing isolated PI 1.7.0 and RackAI Shared Bridge configuration. All six baseline commands passed, including both tests at 100% branch-inclusive coverage. Mechanical intake found no issues and the independent Reviewer approved on its first report.

## Live roles and model evidence

| Role and phase | PI wall time | RackAI prompt / completion tokens | Outcome |
| --- | ---: | ---: | --- |
| Reviewer intake | 38.72 s | 7,772 / 1,330 | Valid approval |
| Specificator first report | 10.45 s | 3,440 / 1,134 | Invalid grounding, first failure at BH-001 |
| Specificator same-role correction | 11.26 s | 3,455 / 1,339 | Invalid grounding, first failure at BH-002 |

`scripts/summarize_run.py` exited 0 and recorded three PI processes, all of which exited 0. RackAI matched the pinned revision and phases to three completed Shared Bridge Maxi-Brain invocations. All reported `qwen3.6-35b-a3b` as the serving model and offered zero PI tools. Aggregate usage was **14,667 prompt tokens plus 3,803 completion tokens, 18,470 total**. Each process received 12 initial file pages. There were zero search requests, page requests or dynamic context expansions.

## Exact blocker and specification fidelity

The reports were decoded into typed specifications. The validator requires each `request_excerpt` and requester constraint to be a literal contiguous substring of the pinned task. The initial BH-001 excerpt combined separated phrases with an ellipsis. Five of nine behavioural excerpts and four constraint entries failed the exact substring check. The controller retained the original report and commissioned one fresh Specificator correction with its diagnostic.

The correction fixed BH-001 and returned 13 behaviours, but BH-002 still used an ellipsis to combine phrases about Unicode. Eight behavioural excerpts and three constraint entries failed the exact substring check. Several excerpts also omitted words or collapsed wrapped task lines. The bounded correction was exhausted, so the controller escalated and did not freeze a specification.

Independent comparison with the task found that the corrected report broadly covered lowercase formatting for empty, Unicode and ordinary inputs, substitution through the existing `Formatter` interface, non-collection-failing tests, and registry extension. Its explicit constraint list omitted the task's prohibitions on existing-test changes, verification changes and a separate abstraction. It also omitted the requirement for typed test methods. Neither report establishes a faithful complete specification. No downstream Tester assessment, Architect scope binding, trace evidence, implementation, or final acceptance ran.

For engineering review, consider supplying controller-indexed verbatim task spans so the Specificator can point to contiguous evidence without retyping it. Preserve the exact provenance and completeness requirements. A grounding diagnostic that lists all mismatched behaviour and constraint entries could give the existing bounded correction enough information to repair the full report.

## Disposition and evidence

CLI exit **1**, `blocked`, after **62.95 s**. One Specificator report correction ran. No transport retry, consultation, normalization, or workflow recovery ran. The original fixture and application checkouts were clean. The candidate matched the baseline byte for byte and no accepted manifest was produced. The qualification changed no application code, model, infrastructure or engineering controls.

Raw artifacts remain on Sidecar. Key references are `run-summary.json`, `rackai-correlation.log`, `015-specificator-output.json`, `017-role-failure.json`, `020-specificator-output.json`, `022-role-failure.json`, `escalation.json` and `status.json`.
