# M3-3 Organization Work Order Fulfillment Replay Receipt Validation

## Change

Code/test commit `9d165634` routes `OrganizationAuthority.fulfill_production_work_order` retries through `replay_duplicate` before the existing accepted-event, causation, and correlation checks. Previously, duplicate recovery searched the receipt IDs for any resolvable matching event, so appending a missing event ID still returned `committed=True`. TDD RED reproduced this result. The retry now rejects the corrupt receipt with `organization_work_order_fulfillment_idempotency_key_reused` and leaves the event-store snapshot unchanged.

The helper does not pin the original `command_id` to the retry. Existing tests establish that exact idempotent retry can use a new command ID, while transaction and event references must remain internally consistent.

No event schema, payload, command contract, or storage-core behavior changed.

## Verification

- Python `3.12.2`; SQLite `3.43.1`; `app.__file__` resolved under the A worktree backend.
- Focused work-contribution fulfillment and public project-step tests returned `15 passed, 2 warnings`.
- Registered selection returned `selected=1 problems=0 improvements=0`.
- Frozen Ownership, Modifier, Equipment, Inventory, and shared-replay selections returned 24/12/87/56/990 nodes, all with zero problems and improvements.
- P-1 code/test scan covered 71 added lines and returned `patterns-scanned=5 credential-pattern-hits=0`; documentation/selection scan covered 39 staged added lines and returned the same. Raw scan logs are `p1-code-scan.log` and `p1-docs-final.log` in the raw output directory. `git diff --check` passed.
- Full backend suite was not run.
- Raw output: `F:\paralls-verification\thread-a\m3-3-work-order-fulfillment-replay-20261128-04\`.

## Status

This closes the `fulfill_production_work_order` receipt-validation path only. `organization_government_runtime.py` is a shared fourth-wave boundary; B was notified in `comms/2026-11-28-thread-a.md`. M3-3 remains in progress; `integration` was not modified.
