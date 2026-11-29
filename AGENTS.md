# Hephaestus engineering rules

- Four distinct roles: Architect, Tester, Developer, Reviewer. External project manager owns scheduling.
- Python 3.14, typed OOP, composition, SOLID, explicit Protocol interfaces at behavioural boundaries.
- No weakening approved tests or standards. Keep each class at most 100 physical lines.
- Prefer at most two substantive parameters; use typed request objects for growing contracts.
- No access to hosted inference: all local inference must route through RackAI Shared Bridge.
- Never grant an implementing agent the authority to change acceptance policy.
- Maintain separation of policy, execution adapters, workflow and target workspace.
- No automated merge, push or deployment without separate operator approval.
- Test deterministic controls and failure cases before integrating live PI.
