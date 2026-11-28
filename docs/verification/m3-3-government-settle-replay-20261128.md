# M3-3 Government Settlement Replay Receipt Validation

## Change

The shared `GovernmentAuthority._settle` helper now validates any existing idempotent result through `replay_duplicate` before returning it. Permit activation, inspection, tax, and permit-verification settlements retain their persisted command digest and event-payload matching rules. Corrupt transaction/event references now return the existing `idempotency_key_reused` rejection rather than escaping as an exception or being accepted. No persisted schema, event payload, command identity, or storage-core behavior changed.

The regression corrupts a successful tax-settlement receipt by appending a missing event ID, retries the same request, and verifies rejection with no store snapshot change. RED reproduced the prior uncaught `KeyError` on the dangling reference.

## Verification

- Python `3.12.2`; SQLite `3.43.1`; `app.__file__` resolved under the A worktree backend.
- Government regulation, Economy settlement, municipal drought contract, government acknowledgment, and municipal certificate focused tests returned `26 passed, 2 warnings`.
- The registered M3-3 Government settlement selection returned `selected=1 problems=0 improvements=0`.
- Frozen Ownership, Modifier, Equipment, Inventory, and shared-replay selections returned `24/0/0`, `12/0/0`, `87/0/0`, `56/0/0`, and `990/0/0`.
- P-1 scanned five credential-pattern families in code/test additions and found zero hits. `git diff --check` passed.
- Full backend suite was not run.
- Raw output: `F:\paralls-verification\thread-a\m3-3-government-settle-replay-20261128-01\`.

## Status

This closes retry receipt validation for the four settlement methods using `_settle`. It does not complete M3-3 repository-wide. `organization_government_runtime.py` is a shared fourth-wave boundary, covered by the project's continuing cross-domain authorization. `integration` was not modified.
