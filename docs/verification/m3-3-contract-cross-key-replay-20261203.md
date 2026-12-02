# M3-3 Contract admission cross-key replay validation

## Finding

At the pre-change B tip, `_validated_duplicate_event` validated the durable transaction and its event vector, then called `replay_duplicate` with the idempotency key read from that transaction. It did not require the key to equal the key requested by the caller. The municipal drought admission path also matched the source advisory and causal metadata without comparing the candidate receipt's key to the request key.

The regression creates a second, internally valid Contract transaction with the same event type, source advisory, causation, and correlation, then substitutes its result under the first request's idempotency index. Before the fix, the request returned that other transaction as `duplicate_replayed`.

## Change

- Code/test commit: `a75924c260df9e2f7624885d0f56d048be4a0e38`.
- `_validated_duplicate_event` now receives the expected idempotency key and rejects a transaction whose durable idempotency record uses another key. All four specialized Contract admission paths supply their request key.
- The new regression asserts the malformed replay is rejected with `idempotency_key_reused` and that the complete store snapshot remains unchanged.
- No event type, schema, stream, or persisted event payload changed. No frozen baseline failure node was modified.

## Verification

- RED: `backend/tests/test_inf3s_government_drought_assessment_contract.py::test_duplicate_rejects_a_valid_receipt_belonging_to_another_idempotency_key` failed because the corrupted replay returned `committed=True`, transaction `tx:command:municipal-drought-contract:alternate`, and `idempotency_status=duplicate_replayed`. Raw output: `F:/paralls-verification/thread-b/contract-cross-key-replay-20261203-01/red.log`.
- Focused command: `& D:\Temp\paralls-g0-py312\Scripts\python.exe -m pytest -q -p no:cacheprovider backend/tests/test_contract_runtime.py backend/tests/test_inf2ae_facility_commissioning_review_contract.py backend/tests/test_inf2ag_public_workshop_service_contract.py backend/tests/test_inf2al_public_milling_session.py backend/tests/test_inf3s_government_drought_assessment_contract.py backend/tests/test_inf3t_municipal_drought_assessment_fulfillment.py`.
- Focused result: `39 passed, 2 warnings`, exit code 0. Environment: Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under this B worktree. `PYTHONPATH` pointed to this worktree's `backend`; `TEMP` and `TMP` were on F:. Environment output: `F:/paralls-verification/thread-b/contract-cross-key-replay-20261203-01/environment.log`; focused output: `F:/paralls-verification/thread-b/contract-cross-key-replay-20261203-01/focused.log`.
- Registered regression selection: `selected=1 problems=0 improvements=0`. Frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections: `24/12/87/56/990`, each with zero problems and improvements. Raw outputs: `F:/paralls-verification/thread-b/contract-cross-key-replay-20261203-02/`.
- `git diff --check` passed. P-1 five-family scan of the 49 added code/test lines returned zero credential-pattern hits; raw output: `F:/paralls-verification/thread-b/contract-cross-key-replay-20261203-01/p1-code.log`.

## A coordination status and remaining work

- Fetched A branch tip: `2345bb0450b1faf27747b601bcb64828b9d49993`. H-A-360 and H-A-363 report an Organization-owned tick-indexed qualification history API, with explicit grant/revoke/unknown states and durable receipt validation. A reports no application production command assembly or authenticated Organization-authority context yet.
- B's current branch does not contain `organization_qualification_runtime.py`. `GameplayReadAs` in this branch still serves Information only. The next independent B-owned reader work is Morale `GameplayReadAs` with the Organization qualification history API after normal integration/coordination. Production assembly through `main.py` remains a shared-boundary item. Presence remains blocked on its authority/source and time contract.
- Full backend, Harness all, production Gate values, deployment, live Unreal transport, and complete siege were not run. M3-3 and M2-2/U7 remain in progress.
