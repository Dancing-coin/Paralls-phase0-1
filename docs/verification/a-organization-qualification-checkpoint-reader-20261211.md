# Organization Qualification checkpoint reader

Date: 2026-12-11  
Scope: A mixed, uncommitted worktree  
A branch: `thread-a/ownership-bond-followup-20261121`  
A HEAD: `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`  
`origin/integration`: `cd79102589670d64ac8d8b342dd91673c4d710e3`  
Python: `3.12.2`; SQLite: `3.43.1`  
`PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`; `app.__file__` resolves inside this A worktree.

## Contract and implementation

The reader uses projector `organization-qualification@2` and projection schema `1`. The checkpoint is scoped to one complete `organization_ref`. Its closed state groups qualification event records and cutover markers by subject/selector, retaining the complete history needed for arbitrary historical `as_of_tick` queries. `source_revision_vector` includes the canonical Organization collection stream, including revision zero before canonical events, and each represented legacy stream.

`create_qualification_checkpoint(store, organization_ref)` validates the current legacy/canonical histories and returns a `ProjectionCheckpoint` for the caller to persist. `qualification_at()` automatically selects the latest stored checkpoint for the Organization. It validates projector and schema identity, scope, checksum, state shape, ordered applied IDs, exact source event records, stream revision vectors and current source heads. It reads qualification events after the checkpoint's global position, applies only that Organization's qualification events, then validates the merged projection and cutover fences before resolving historical status.

Malformed or incompatible checkpoint state, missing prefix events, changed cutover fence, malformed tail, or source revision mismatch returns `unknown`. Qualification reads create no events or receipts. When a checkpoint exists, validation failure returns `unknown`; full-history resolution runs when no checkpoint exists. Unrelated global events may occur between Organization events, so the reader requires strictly increasing relevant global positions and contiguous revisions within each source stream.

The checkpoint contains one Organization's qualification history. Implementation code and regression tests are confined to `organization_qualification_runtime.py` and its test module, with a corresponding update to the qualification selection.

## TDD and verification

The RED run added tests for checkpoint creation/consumption and invalid-checkpoint fail-closed behavior. Before implementation, pytest collection failed on the expected missing `create_qualification_checkpoint` API. Raw output: `F:/paralls-verification/thread-a/a-orgqual-checkpoint-red-20261211-01/pytest.log`, exit `2`.

Final focused command:

```powershell
F:\codex-temp\thread-a-python312\Scripts\python.exe -m pytest -q `
  backend/tests/test_organization_qualification_runtime.py `
  backend/tests/test_morale_read_as.py `
  backend/tests/test_morale_websocket_read.py `
  backend/tests/test_morale_production_websocket.py `
  backend/tests/test_population_activation_presence_service.py `
  backend/tests/test_place_passability_runtime.py
```

Result: `116 passed, 1 xfailed, 10 warnings`, exit `0`. Raw output: `F:/paralls-verification/thread-a/a-orgqual-checkpoint-final-20261211-02/pytest.log`. The xfailed test is reported as xfailed and is not counted as a pass.

The updated qualification selection ran with:

```powershell
F:\codex-temp\thread-a-python312\Scripts\python.exe docs/verification/absorb-main-3bf3418e/compare_selection.py `
  --repo F:\codex-temp\paralls-v2-thread-a-bond-20261121 `
  --selection docs/verification/selection/m2-2-organization-qualification.json `
  --output F:\paralls-verification\thread-a\a-orgqual-checkpoint-selection-20261211-03
```

Result: `selected=41 problems=0 improvements=0`, exit `0`. Raw comparison and batches are under `F:/paralls-verification/thread-a/a-orgqual-checkpoint-selection-20261211-03/`.

All pytest and compare commands set `PYTHONPATH` to the A worktree's `backend`, verified `app.__file__` in the A worktree, and set `TEMP`, `TMP`, and `TMPDIR` beneath unique F-drive verification directories.

## Unverified

Results apply to the mixed A worktree. Isolated-commit and clean-checkout validation, integration, full backend, Harness `all`, deployment, production checkpoint scheduling, remaining M2-2/U7 requirements, Owner declaration/Pack admission, and M8 remain open. The checkpoint-aware path is available to Morale and Presence readers that call `qualification_at()`.

- H-A-784 docs Harness: `scripts/verification/harness.py --profile docs --export-evidence F:/paralls-verification/thread-a/a-orgqual-checkpoint-docs-20261211-01` passed all six checks, `overall_docs_passed=True`, cleanup passed, exit `0`. Python `3.12.2`; internal run scope and temporary paths were under F. Documentation consistency only.
