# M3-3 Production completed-work evidence replay receipt validation

## Scope

Code commit `3dd6f39b85b0fa94394b38f1295f3c83c680a5ee` routes `record_completed_work_evidence` retries through the shared `replay_duplicate` validator before its existing source/request checks. It verifies the durable transaction and idempotency record, complete committed-event vector, global-sequence range, and resulting stream revisions. Event shape and request-level validation remain unchanged.

`construction_production_runtime.py` remains unassigned in `docs/v2-coordination/BOUNDARIES.md`. A recorded this bounded M3-3 R2 extension in `docs/v2-coordination/comms/2026-12-03-thread-a.md` under the user's continuing full Thread A authorization. This does not establish bilateral ownership agreement.

## Verification

| Check | Result |
|---|---|
| RED | The new regression returned `committed=True` for a receipt with corrupted `resulting_stream_revisions`. Raw output: `F:/paralls-verification/thread-a/m3-3-production-evidence-red-20261203-01/red.log`. |
| Focused suite | Completed-work evidence, wage consumer, production work-contribution and public-project completion tests: `40 passed, 2 warnings`. Raw output: `F:/paralls-verification/thread-a/m3-3-production-evidence-verification-20261203-01/focused.log`. |
| Frozen selections | Ownership/Modifier/Equipment/Inventory/shared-replay: `24/12/87/56/990`, each `problems=0 improvements=0`. Raw outputs are in `F:/paralls-verification/thread-a/m3-3-production-evidence-verification-20261203-01/`. |
| Environment | Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified. Pytest temporary files and logs were directed to F. |
| `git diff --check` | Passed. |
| Full backend / Harness all | Not run. |

## Coverage limits

The new test corrupts the resulting revision map and verifies the complete exported store snapshot remains unchanged. Existing coverage checks exact retries, changed requests, checkpoint-tail projection, and downstream consumers. Other malformed receipt fields and durable reopen for this retry were not exercised. This closes only this M3-3 R2 path. M3-3 remains in progress.
