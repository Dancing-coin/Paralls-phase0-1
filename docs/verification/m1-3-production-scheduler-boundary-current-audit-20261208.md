# M1-3 current production scheduler boundary audit

Date: 2026-12-08
Source A code tip: `a0c61a2290306b99ee5c73931749c6561ef91001` (later A commits through `f14f7ade` changed documentation only in `backend/` and `packs/`).

## Static evidence

- `rg -n 'integrate\(' backend/app packs -g '*.py'` finds only the method definition `backend/app/gameplay/pool_runtime.py:538`. No production caller was found. The direct-call search `rg -n '\.integrate\(' backend/app packs -g '*.py'` has no matches.
- `rg -n 'rate_per_tick|integration:' packs` finds current Pool content only with `integration: {mode: "none"}`. No package declares a non-zero `rate_per_tick`.
- The approved Gate values are present and were dynamically checked through the M6-5 package loader. The resolved Gate integrity Pool is explicitly `integration: none`, so those values configure bounds, hysteresis, and impacts without defining continuous deterioration.
- `temporal_process_work` exists as a pure selector in `backend/app/gameplay/process_runtime.py` and is referenced by tests, but `rg -n 'temporal_process_work\(' backend/app -g '*.py'` finds no production caller.
- `backend/app/gameplay/production_process_runtime.py` writes domain-owned lifecycle events for production run start/finish/failure. It does not persist `next_tick` or `scheduled_world_tick`; the current production recipe package files inspected in `packs/` define no tick policy or duration.

## Assessment

The Pool integration primitive accepts explicit ticks and a stable window reference. The current codebase has no production-rate Pool content and no production caller that connects authoritative time to `PoolAuthorityService.integrate`. Existing gate facts are event-driven, and the package explicitly selects no integration. Adding a rate or cadence for that content would introduce gameplay values that are absent from the formal spec and the approved Gate decision.

M1-3 is therefore still open for the production temporal path. The next domain input needed is a real time-varying Pool model with its FactType/Owner, rate source and units, authoritative time interval, revision boundaries, threshold behavior, and pause/handoff/version settlement rules. This is not a B dependency. A can proceed when an existing domain model supplies those values or the project owner selects a concrete production model. No runtime or package code was changed by this audit.

## Verification status

Static-only. No pytest, registered selection, frozen selection, full backend, Harness all, deployment, live Unreal, U7/U9, or full siege was run for this audit. U1–U10 were not reassessed.
