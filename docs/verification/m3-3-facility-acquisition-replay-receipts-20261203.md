# M3-3 Facility acquisition replay receipt validation

## Scope

Code commit `33e42a2ea4f7ef6b194ce9b3e9abb1cfa036931f` validates the shared durable receipt before returning an exact facility acquisition retry. Existing acquisition checks for command, causation, correlation, stream, facility and plot identity remain in place. The persisted event schema and normal write path did not change.

`construction_production_runtime.py` is unassigned in `docs/v2-coordination/BOUNDARIES.md`. A recorded this bounded M3-3 R2 extension in `docs/v2-coordination/comms/2026-12-03-thread-a.md` under the user's continuing full Thread A authorization. This does not establish bilateral ownership agreement.

## Verification

| Check | Result |
|---|---|
| RED | The regression returned `committed=True` for a receipt with corrupted `resulting_stream_revisions`. Raw output: `F:/paralls-verification/thread-a/m3-3-facility-acquisition-red-20261203-01/red.log`. |
| Focused suite | Construction runtime, generic content, construction start, facility repair, and lifecycle transition tests: `67 passed, 2 warnings`. Raw output: `F:/paralls-verification/thread-a/m3-3-facility-acquisition-verification-20261203-01/focused.log`. |
| Frozen selections | Ownership/Modifier/Equipment/Inventory/shared-replay: `24/12/87/56/990`, each `problems=0 improvements=0`. Raw outputs are in `F:/paralls-verification/thread-a/m3-3-facility-acquisition-verification-20261203-01/`. |
| Environment | Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified. Pytest temp files and logs were directed to F. |
| `git diff --check` | Passed. |
| Full backend / Harness all | Not run. |

## Coverage limits

The new test corrupts the resulting revision map and verifies the exported store snapshot remains unchanged. Existing tests cover exact duplicate acceptance, changed-command rejection, and acquisition event stream/privacy/identity tampering. Other malformed receipt fields and durable reopen for this retry were not exercised. This closes only the facility acquisition retry path. M3-3 remains in progress.
