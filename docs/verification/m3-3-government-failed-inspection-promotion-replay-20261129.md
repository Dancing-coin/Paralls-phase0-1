# M3-3 Government Failed Inspection Promotion Replay Validation

## Change

Code/test commit `012f796f` validates the durable transaction and event receipt before duplicate success in `promote_failed_branch_inspection`. The check uses the failed-promotion command and transaction identity, then preserves the existing branch-source and `passed=False` semantic checks. Corrupt references use the existing `idempotency_key_reused` rejection.

The regression injects a missing event ID into a successful failed-inspection promotion receipt and retries. Before the fix, the handler returned the missing event ID as its error code; the retry now rejects with no writes.

## Verification

- Python `3.12.2`; SQLite `3.43.1`; `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Failed inspection promotion tests returned `9 passed, 2 warnings`.
- Registered M3-3 selection returned `selected=1 problems=0 improvements=0`.
- Frozen Ownership, Modifier, Equipment, Inventory, and shared-replay selections returned `24/0/0`, `12/0/0`, `87/0/0`, `56/0/0`, and `990/0/0`.
- P-1 code/test scan checked five credential-pattern families and returned `patterns-scanned=5 credential-pattern-hits=0`. `git diff --check` passed.
- Full backend suite was not run.
- Raw outputs: RED `F:\paralls-verification\thread-a\m3-3-government-failed-inspection-replay-20261129-01\`; focused tests `...-02\`; frozen selections `F:\paralls-verification\thread-a\m3-3-government-failed-inspection-replay-20261129-selections-01\`; P-1 code/test `...-03\p1-scan.log`; registered selection `...-04\` and `...-03\registered-selection.log`; docs scan `...-05\p1-docs-scan.log`.

## Status

This closes the corrupt-receipt replay path in failed branch-inspection promotion only. The shared fourth-wave runtime was disclosed to B in `docs/v2-coordination/comms/2026-11-28-thread-a.md`. M3-3 remains in progress. `integration` was not modified.
