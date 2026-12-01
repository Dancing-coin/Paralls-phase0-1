# M3-3 Contract fulfillment replay follow-up

## Scope

- Code/test commit: `5e1b4fda39395da5695dd30a489af039f5ef9743`.
- The change validates durable replay receipts in facility commissioning review, public workshop, and municipal drought assessment fulfillment. Contract admission replay now validates that the event returned by the store matches the durable transaction event at the requested index.
- The implementation uses shared `replay_duplicate` receipt checks. It does not change event types, schemas, streams, or write vectors.
- This closes only the replay paths covered here. M3-3 remains in progress.

## RED and focused tests

- RED at the pre-change implementation reproduced four acceptance defects: public workshop admission accepted a mismatched event-index receipt; public workshop fulfillment accepted a result for a different transaction; facility commissioning fulfillment and municipal drought fulfillment accepted results for different transactions. The failing tests and assertions are preserved in `F:/paralls-verification/thread-b/contract-r2-followup-20261201-01/workshop-entry-red.log`, `workshop-red.log`, and `commissioning-municipal-red.log`.
- Python was `3.12.2`; `app.__file__` resolved to this B worktree. SQLite was `3.43.1`. The Python executable was `D:\Temp\paralls-g0-py312\Scripts\python.exe`; `TEMP`, `TMP`, and raw outputs were on F:. Environment output: `F:/paralls-verification/thread-b/contract-r2-followup-20261201-02/environment.log`.
- Focused command: `& D:\Temp\paralls-g0-py312\Scripts\python.exe -m pytest -q -p no:cacheprovider backend/tests/test_contract_runtime.py backend/tests/test_inf2ae_facility_commissioning_review_contract.py backend/tests/test_inf2ag_public_workshop_service_contract.py backend/tests/test_inf2al_public_milling_session.py backend/tests/test_inf3s_government_drought_assessment_contract.py backend/tests/test_inf3t_municipal_drought_assessment_fulfillment.py` with `PYTHONPATH` set to this worktree's `backend` directory.
- Result: `38 passed, 2 warnings`, exit code 0. Raw output: `F:/paralls-verification/thread-b/contract-r2-followup-20261201-02/focused-contract.log`.
- `git diff --check` passed. P-1 five-family scan of the 237 added code/test lines returned zero hits; the documentation/selection scan also returned zero hits. Raw outputs are `F:/paralls-verification/thread-b/contract-r2-followup-20261201-01/p1-code.log` and `F:/paralls-verification/thread-b/contract-r2-followup-20261201-02/p1-docs.log`.

## Selection comparison

The Contract selection is bound to code commit `5e1b4fda39395da5695dd30a489af039f5ef9743`. The frozen selections use the `absorb-main-3bf3418e` baseline and comparison script.

| Selection | Selected | Problems | Improvements |
|---|---:|---:|---:|
| Contract fulfillment replay follow-up | 5 | 0 | 0 |
| Ownership | 24 | 0 | 0 |
| Modifier | 12 | 0 | 0 |
| Equipment | 87 | 0 | 0 |
| Inventory | 56 | 0 | 0 |
| Shared replay | 990 | 0 | 0 |

Raw outputs: `F:/paralls-verification/thread-b/contract-r2-followup-20261201-04/`. Each comparison was run serially into a new output directory. The shared replay selection contained 990 nodes and completed with zero problems or improvements. An earlier invocation failed before test collection because its wrapper created the output directory before calling the comparison script; the final serial run used fresh output paths and completed successfully.

## Remaining verification

- Full backend and Harness all were not run.
- This does not complete M3-3 or Architecture v2, and does not resolve M2-2/U7 Organization qualification history or Presence historical breach/impact contracts.
- Production Gate values, deployment, live Unreal transport, and complete siege remain unverified.
