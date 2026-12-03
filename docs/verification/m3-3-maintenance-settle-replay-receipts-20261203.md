# M3-3 Construction maintenance obligation settlement replay receipt validation

## Scope

Code commit `0a4cf7893c95472b398fc74b28de4004fdcaee2c` routes `settle_maintenance_obligation` duplicate retries through the shared `replay_duplicate` validator before applying its existing event-to-request checks. It verifies the durable transaction, committed-event vector, global-sequence range and resulting stream revisions. Exact duplicate behavior and persisted event shape are preserved.

`construction_production_runtime.py` is unassigned in `docs/v2-coordination/BOUNDARIES.md`. This bounded extension to the M3-3 R2 replay audit is recorded in `docs/v2-coordination/comms/2026-12-03-thread-a.md` under the user's continuing full Thread A authorization. It does not assert bilateral ownership agreement.

## Verification

| Check | Result |
|---|---|
| RED | The regression test returned `committed=True` for a result with corrupted `resulting_stream_revisions`. Raw output: `F:/paralls-verification/thread-a/m3-3-maintenance-settle-red-20261203-01/red.log`. |
| Focused smoke | New regression, changed duplicate and event-tamper tests: `3 passed, 2 warnings`. Raw output: `F:/paralls-verification/thread-a/m3-3-maintenance-settle-green-20261203-01/focused.log`. |
| Related focused suite | Five production evidence, construction content, maintenance obligation/action and shared Owner runtime test files: `81 passed, 2 warnings`. Raw output: `F:/paralls-verification/thread-a/m3-3-maintenance-settle-verification-20261203-02/focused.log`. |
| Frozen selections | Ownership/Modifier/Equipment/Inventory/shared-replay: `24/12/87/56/990`, each `problems=0 improvements=0`. Raw outputs are in `F:/paralls-verification/thread-a/m3-3-maintenance-settle-verification-20261203-02/`. |
| Environment | Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` in the A worktree were verified. Pytest temp files and captured logs were placed on F. |
| `git diff --check` | Passed. |
| Full backend / Harness all | Not run. |

The first expanded focused command used a nonexistent test filename and collected no tests. It exited 4. The corrected command used repository-listed test paths and produced the results above. The raw command output remains in `F:/paralls-verification/thread-a/m3-3-maintenance-settle-verification-20261203-01/`.

## Coverage limits

The new regression corrupts the resulting revision map and asserts the complete exported store snapshot remains unchanged. Related tests cover exact and changed-request retries and event tamper detection. Other malformed receipt fields and durable reopen for this retry were not exercised. This closes only this M3-3 R2 retry branch. Full backend and Harness all remain unverified, and M3-3 remains in progress.
