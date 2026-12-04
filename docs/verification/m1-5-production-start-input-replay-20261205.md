# M1-5 Production start replay input validation

## Scope

`ConstructionProductionAuthority.settle_start_run` accepted an idempotent retry when the run, facility, recipe reference, and start tick matched, even if other values persisted in `run_started` had changed. The regression test reproduces a changed recipe duration being returned as `duplicate_replayed`.

The fix builds the `run_started` payload from the same inputs for both append and retry validation. Replay now requires exact payload equality after validating the committed receipt. This binds the finish tick, recipe snapshot, reservation refs and evidence, worker contributions, due-policy revision, and recipe provenance. Changed inputs return `idempotency_key_reused` without writes. Exact retries keep the original receipt, including the three-event Process start receipt.

No event type, schema, storage API, or start behavior changed. The runtime remains unassigned in `BOUNDARIES.md`. The scoped notice is recorded in `docs/v2-coordination/comms/2026-12-05-thread-a.md`.

## Environment

- Branch `thread-a/ownership-bond-followup-20261121`
- Tested base commit `19e7ffc8f4ff0a2ba171dc1febe65807584b5aba`
- Python `3.12.2`
- SQLite `3.43.1`
- `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- Python environment and all pytest temp/output paths used for this run are on F:.

## Evidence

- RED on detached parent `19e7ffc8f4ff0a2ba171dc1febe65807584b5aba`: one test failed because changed duration returned `duplicate_replayed`. Raw output: `F:\paralls-verification\thread-a\production-start-input-replay-red-parent-20261205-02\pytest.log`.
- Focused Production/Process/recipe/reservation/worker tests: `107 passed, 2 warnings`. Command used Python 3.12.2 with `-B -m pytest -q` over `test_production_process_adapter.py`, `test_recipe_production_construction.py`, `test_construction_production_generic_content.py`, and `test_inf4v_production_work_contribution_acceptance.py`. Raw output: `F:\paralls-verification\thread-a\production-start-input-replay-focused-20261205-01\pytest.log`.
- Registered M1-5 Production Process adapter selection: `selected=39 problems=0 improvements=0`.
- Frozen selections: Ownership `24`, Modifier `12`, Equipment `87`, Inventory `56`, Shared Replay `990`, all with zero problems and improvements. Outputs: `F:\paralls-verification\thread-a\production-start-input-replay-selections-20261205-01\`.
- `git diff --check` passed before evidence and ledger updates.

## Not covered

- Full backend and Harness `all` were not run in this increment.
- This does not complete M1-5, Production Process temporal scheduling, M2-2/U7, or Architecture v2.
- No integration or main ref was modified.
