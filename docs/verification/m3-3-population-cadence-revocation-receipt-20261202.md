# M3-3 Population cadence revocation receipt validation

## Scope

`RuntimeCadencePublisher.revoke_cadence` previously returned a durable idempotency result as `duplicate_replayed` after comparing only the first committed event payload. It did not validate the transaction, complete event vector, or `resulting_stream_revisions`.

The exact retry path now validates the receipt through `replay_duplicate`, including the expected event type, command ID, and transaction ID. A request with changed payload retains the existing `idempotency_key_reused` rejection. A malformed matching receipt returns a rejected result and performs no append.

## Evidence

- Base commit: `d5558cff0f8d72064a570139be9c05d5101d7204`.
- Python: `3.12.2`.
- SQLite: `3.43.1`.
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- RED: `test_world_admin_revocation_rejects_corrupt_duplicate_receipt` failed before the implementation because the damaged revision vector was returned as committed `duplicate_replayed`. Raw log: `F:\paralls-verification\thread-a\cadence-revoke-tdd-20261202-01\red.log`.
- Fresh post-change focused recovery tests: `29 passed, 2 warnings`, exit 0. Raw log: `F:\paralls-verification\thread-a\cadence-revoke-tdd-20261202-03\focused.log`.
- Fresh post-change frozen Ownership, Modifier, Equipment, Inventory, and shared-replay selections returned `24/0/0`, `12/0/0`, `87/0/0`, `56/0/0`, and `990/0/0` in selected/problems/improvements order. Raw summaries and runner outputs: `F:\paralls-verification\thread-a\cadence-revoke-tdd-20261202-03\`.
- Environment log: `F:\paralls-verification\thread-a\cadence-revoke-tdd-20261202-03\environment.log` records Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under this A worktree. Selection runner output was directed to F:.
- `git diff --check` returned no whitespace errors.

## Status

- Verified: focused recovery tests and all five frozen selections at the current worktree state. This is merged worktree-state evidence, not isolated commit evidence.
- Static: the change is limited to exact duplicate replay in `revoke_cadence` and uses the shared receipt validator.
- Not verified: full backend, complete M3-3, full Architecture v2, production deployment, and live Unreal transport.
- Coordination: `runtime_publication.py` is not explicitly assigned in `BOUNDARIES.md`. A notified B in `comms/2026-12-02-thread-a.md` before this bounded follow-up. The B branch fetched for review had no coordination response file, so bilateral ownership agreement remains unverified.
- `integration` and `main` were not modified. Production Gate values remain unconfigured.
