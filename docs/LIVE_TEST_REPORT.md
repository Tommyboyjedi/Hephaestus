# Live deployment evidence template

Use this template in a PR comment or a sanitized report commit. Do not mark checks passed unless
observed on Sidecar at the recorded revision. All raw artifacts remain on the host.

## Run identity

| Field | Observation |
| --- | --- |
| Tested commit SHA | NOT RUN |
| Timestamp / run identifier | NOT RUN |
| Python / PI / verification tool versions | NOT RUN |
| Stage reached | NOT RUN |
| CLI exit code and status | NOT RUN |
| Original target Git revision | NOT RUN |

## Gates

| Gate | Pass / fail / not run | Sanitized evidence |
| --- | --- | --- |
| Local architecture audit | NOT RUN | |
| Local quality suite (count / coverage) | NOT RUN | |
| PI CLI compatibility | NOT RUN | |
| Dedicated configuration and isolation probes | NOT RUN | |
| Actual Shared Bridge / Maxi-Brain routing | NOT RUN | |
| Smoke baseline green | NOT RUN | |
| Independent intake and design | NOT RUN | |
| Tester meaningful red failure | NOT RUN | |
| Reviewer preflight | NOT RUN | |
| Developer implementation | NOT RUN | |
| Full final quality and architecture gates | NOT RUN | |
| Independent tester / reviewer acceptance | NOT RUN | |
| Original checkout unchanged | NOT RUN | |
| Accepted manifest matches candidate | NOT RUN | |

## Performance

Record wall-clock time per role, invocation count, model tokens and throughput only where
measured, consultations, retries, recovery rounds, total elapsed time and final status.
Mark unavailable metrics unavailable rather than estimating.

## Blocker (one report per distinct failure)

- Stage and exact tested commit:
- Classification: host / PI adapter / bridge / model response / governance / application / unknown
- Expected vs observed:
- Smallest reproducible command or scenario (redacted):
- Exit code and relevant sanitized error excerpt:
- Evidence filenames or relative run references:
- What changed on host, if anything:
- Recommended next action / owner:

Stop the affected stage if an application fix or operator decision is needed. Report on the
deployment PR, preserving the original evidence. Rerun against a fresh output directory after
a reviewed fix. Never share credentials, private configuration, raw prompts or unredacted logs.
