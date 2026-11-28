# M3-3 Operating-Window Due Batch Replay Receipt Validation

## Change

Code/test commit `d9578e4c` validates the durable transaction and event receipt in `record_operating_windows_due_batch` before grouping committed events by stream. Invalid receipts produce an `idempotency_key_reused` result for each request with `append_count=0`. Valid batch event payloads and submission behavior are unchanged.

The regression injects a missing event ID into a committed batch receipt and retries the same batch. Before the fix, the missing reference escaped as `KeyError`; the retry now rejects without event or transaction writes.

## Verification

- Python `3.12.2`; SQLite `3.43.1`; `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Focused operating-window and legacy payroll tests returned `25 passed, 2 warnings`.
- Registered M3-3 selection returned `selected=1 problems=0 improvements=0`.
- Frozen Ownership, Modifier, Equipment, Inventory, and shared-replay selections returned `24/0/0`, `12/0/0`, `87/0/0`, `56/0/0`, and `990/0/0`.
- P-1 code/test scan checked five credential-pattern families and returned `patterns-scanned=5 credential-pattern-hits=0`. `git diff --check` passed.
- Full backend suite was not run.
- Raw outputs: RED `F:\paralls-verification\thread-a\m3-3-operating-window-batch-replay-20261129-01\`; focused verification `...-02\`; related tests `...-03\`; frozen selections `F:\paralls-verification\thread-a\m3-3-operating-window-batch-replay-20261129-selections-01\`; registered selection `F:\paralls-verification\thread-a\m3-3-operating-window-batch-replay-20261129-05\` and `...-04\registered-selection.log`; P-1 code/test `...-04\p1-scan.log`; documentation scan `...-06\p1-docs-scan.log`.

## Status

This closes the corrupt-receipt failure in the batch duplicate path only. `organization_government_runtime.py` is a shared fourth-wave boundary, and B was notified in `docs/v2-coordination/comms/2026-11-28-thread-a.md`. M3-3 remains in progress. `integration` was not modified.
