# M3-3 Organization Lifecycle Replay Validation

## Change

`GovernmentAuthority._append_platform_organization_lifecycle` now validates duplicate receipts with `replay_duplicate` before dereferencing the committed event. It verifies the durable transaction, command and transaction identity, single-event vector, and event type, then preserves the existing exact payload comparison and rejection code.

The regression commits an admitted lifecycle transition, replaces the event ID returned by `get_by_idempotency` with a missing ID of the same cardinality, and retries. Before the fix this raised `KeyError`; it now rejects without changing the store snapshot.

## Verification

- Python `3.12.2`; SQLite `3.43.1`; `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- TDD RED returned `1 failed, 2 warnings` with `KeyError('event:missing-organization-lifecycle')`. Raw output: `F:\paralls-verification\thread-a\organization-lifecycle-replay-red-20261129-01\red.log`.
- Focused Organization descriptor-binding and platform-runtime tests returned `22 passed, 3 warnings` in `0.45s`. Raw output: `F:\paralls-verification\thread-a\organization-lifecycle-replay-focused-20261129-01\focused.log`.
- Registered selection returned `selected=1 problems=0 improvements=0`. Frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, each with zero problems and improvements. Raw logs: `F:\paralls-verification\thread-a\organization-lifecycle-replay-selections-20261129-01\`.
- P-1 scanned the staged additions across five credential-pattern families: `patterns-scanned=5 credential-pattern-hits=0`. Final raw output: `F:\paralls-verification\thread-a\organization-lifecycle-replay-p1-20261129-01\p1-scan-final.log`.
- Full backend suite was not run for this increment.

## Status

This closes only the corrupted duplicate receipt path for Organization lifecycle transitions. It adds no event or schema changes and does not modify the storage core. M3-3 remains in progress; `integration` was not modified.
