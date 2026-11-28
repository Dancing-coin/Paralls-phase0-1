# M3-3 Operating-Window Replay Receipt Validation

## Change

Code/test commit `64230527` validates the durable transaction and event receipt before duplicate success in `close_operating_window` and `record_operating_window_due`. Both paths use the existing `replay_duplicate` helper with the constructed command digest and expected event type. Corrupt receipts retain the existing `idempotency_key_reused` rejection. The due command's unindexed historical-event recovery path, event payloads, schemas, and storage core are unchanged.

Two regressions inject a missing committed event ID into an otherwise successful receipt, retry the same command, and assert rejection with no event or transaction writes. Before the fix, both RED tests returned `committed=True`.

## Verification

- Python `3.12.2`; SQLite `3.43.1`; `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Focused operating-window and legacy payroll tests returned `24 passed, 2 warnings`.
- Registered M3-3 selection returned `selected=2 problems=0 improvements=0`.
- Frozen Ownership, Modifier, Equipment, Inventory, and shared-replay selections returned `24/0/0`, `12/0/0`, `87/0/0`, `56/0/0`, and `990/0/0`.
- P-1 code/test scan checked five credential-pattern families and returned `patterns-scanned=5 credential-pattern-hits=0`. `git diff --check` passed.
- Full backend suite was not run.
- Raw outputs: RED `F:\paralls-verification\thread-a\m3-3-operating-window-replay-20261129-01\`; focused verification `...-03\`; related tests `...-04\`; frozen selections `F:\paralls-verification\thread-a\m3-3-operating-window-replay-20261129-selections-01\`; P-1 `...-05\p1-scan.log`; registered selection `...-06\` and `...-05\registered-selection.log`.

## Status

This closes the duplicate-receipt validation gap in the two operating-window commands only. `organization_government_runtime.py` is a shared fourth-wave boundary, and B was notified in `docs/v2-coordination/comms/2026-11-28-thread-a.md`. M3-3 remains in progress. `integration` was not modified.
