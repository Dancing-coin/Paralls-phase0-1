# M3-3 Public project step replay receipt validation

## Scope

Code commit `6044f6266e4cf9263305f53762514e6e09eb8b3d` routes public project step retries through `replay_duplicate` before checking the stored source, revision, causation and correlation fields. It preserves exact retry behavior where a new command ID reuses the same idempotency key, as well as the existing `public_project_step_idempotency_key_reused` rejection for invalid retries. Persisted event shape is unchanged.

`construction_production_runtime.py` is unassigned in `docs/v2-coordination/BOUNDARIES.md`. A recorded this bounded M3-3 R2 extension in `docs/v2-coordination/comms/2026-12-03-thread-a.md` under the user's continuing full Thread A authorization. This does not establish bilateral ownership agreement.

## Verification

| Check | Result |
|---|---|
| RED | The regression returned `committed=True` for a receipt with corrupted `resulting_stream_revisions`, including retry with a different command ID. Raw output: `F:/paralls-verification/thread-a/m3-3-public-project-step-red-20261203-01/red.log`. |
| Focused suite | Public project step completion and upstream workshop service contract tests: `9 passed, 2 warnings`. Raw output: `F:/paralls-verification/thread-a/m3-3-public-project-step-verification-20261203-02/focused.log`. |
| Frozen selections | Ownership/Modifier/Equipment/Inventory/shared-replay: `24/12/87/56/990`, each `problems=0 improvements=0`. Raw outputs are in `F:/paralls-verification/thread-a/m3-3-public-project-step-verification-20261203-02/`. |
| Environment | Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified. Pytest temp files and logs were directed to F. |
| `git diff --check` | Passed. |
| Full backend / Harness all | Not run. |

## Coverage limits

The regression corrupts the resulting revision map and verifies that the complete exported store snapshot remains unchanged. Existing tests cover exact duplicate replay with a new command ID, changed-request rejection, and checkpoint-tail projection. Other malformed receipt fields and durable reopen for this retry were not exercised. M3-3 remains in progress.
