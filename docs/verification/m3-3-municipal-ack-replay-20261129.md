# M3-3 Government Municipal Certificate Acknowledgment Replay Validation

## Change

Code/test commit `777e1090` validates the durable transaction and event receipt before duplicate success in `acknowledge_municipal_drought_assessment_certificate`. It checks the persisted request digest, expected event type, command ID, and transaction ID before applying the existing certificate and request-digest semantic checks. Corrupt receipts retain the `idempotency_key_reused` rejection.

The regression injects a missing event ID into a successful acknowledgment receipt and retries the same intent. Before the fix, the missing reference escaped as `KeyError`; the retry now rejects without event or transaction writes.

## Verification

- Python `3.12.2`; SQLite `3.43.1`; `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Government acknowledgment and ownership certificate tests returned `15 passed, 2 warnings`.
- Registered M3-3 selection returned `selected=1 problems=0 improvements=0`.
- Frozen Ownership, Modifier, Equipment, Inventory, and shared-replay selections returned `24/0/0`, `12/0/0`, `87/0/0`, `56/0/0`, and `990/0/0`.
- P-1 code/test scan checked five credential-pattern families and returned `patterns-scanned=5 credential-pattern-hits=0`. `git diff --check` passed.
- Full backend suite was not run.
- Raw outputs: RED `F:\paralls-verification\thread-a\m3-3-municipal-ack-replay-20261129-01\`; focused verification `...-02\`; frozen selections `F:\paralls-verification\thread-a\m3-3-municipal-ack-replay-20261129-selections-01\`; P-1 code/test `...-03\p1-scan.log`; registered selection `...-05\` and `...-04\registered-selection.log`; documentation scan `...-06\p1-docs-scan.log`.

## Status

This closes duplicate-receipt validation for this Government acknowledgment path only. `organization_government_runtime.py` is a shared fourth-wave boundary, and B was notified in `docs/v2-coordination/comms/2026-11-28-thread-a.md`. M3-3 remains in progress. `integration` was not modified.
