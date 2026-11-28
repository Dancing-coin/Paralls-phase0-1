# M3-3 Organization Role Assignment Replay Receipt Validation

## Change

Code/test commit `880cb39b` routes `OrganizationAuthority.settle_role_assignment` retries through `replay_duplicate` before the existing exact event field checks. Previously, the method dereferenced every event ID in the durable receipt directly. TDD RED reproduced an uncaught `KeyError` when the receipt included a missing event ID. The retry now returns the existing `idempotency_key_reused` rejection without writes.

The invalid-replay rejection uses Organization's existing `_organization_window_rejected` result factory. No event schema, payload, command contract, or storage-core behavior changed.

## Verification

- Python `3.12.2`; SQLite `3.43.1`; `app.__file__` resolved under the A worktree backend.
- TDD RED: the new test failed with `KeyError: 'missing:role-assignment'` at the direct `get_event` receipt dereference.
- Focused role assignment and Organization promotion tests returned `22 passed, 2 warnings`.
- Registered role-assignment selection returned `selected=1 problems=0 improvements=0`.
- Frozen Ownership, Modifier, Equipment, Inventory, and shared-replay selections returned 24/12/87/56/990 nodes, all with zero problems and improvements.
- P-1 code/test scan returned `patterns-scanned=5 credential-pattern-hits=0`; documentation/selection scan returned the same. `git diff --check` passed.
- Full backend suite was not run.
- Raw output: `F:\paralls-verification\thread-a\m3-3-organization-role-assignment-replay-20261128-04\`.

## Status

This closes the `settle_role_assignment` receipt-reference path only. `organization_government_runtime.py` is a shared fourth-wave boundary; B was notified in `comms/2026-11-28-thread-a.md`. M3-3 remains in progress; `integration` was not modified.
