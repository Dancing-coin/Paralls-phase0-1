# M3-3 Organization Grain Intake Replay Receipt Validation

## Change

Commit `2cf41e18` replaces the grain-intake path's digest-only duplicate return with the shared `replay_duplicate` validator. Exact retries now validate the durable transaction, command identity, event count, event type, event references, sequence range, and resulting stream revisions before returning success. Corrupt receipts use the existing `idempotency_key_reused` rejection. No event schema, payload, command contract, or storage-core behavior changed.

The new regression appends a missing event reference to a successful grain-intake receipt, retries the same request, and asserts rejection with no additional store writes. RED returned `committed=True` before the fix.

## Verification

- Python `3.12.2`; SQLite `3.43.1`; `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Focused Organization grain-intake, Economy acceptance, Inventory custody, and descriptor-binding tests returned `47 passed, 3 warnings`.
- The registered M3-3 grain-intake regression selection returned `selected=1 problems=0 improvements=0`.
- Frozen Ownership, Modifier, Equipment, Inventory, and shared-replay selections returned `24/0/0`, `12/0/0`, `87/0/0`, `56/0/0`, and `990/0/0`.
- P-1 scanned five credential-pattern families separately for code/test and documentation/selection additions. Each returned `patterns-scanned=5 credential-pattern-hits=0`. `git diff --check` passed.
- Full backend suite was not run.
- Raw output: `F:\paralls-verification\thread-a\m3-3-organization-grain-intake-replay-20261128-01\`; P-1 logs are `p1-code-scan.log` and `p1-docs-scan.log`.

## Status

This closes the `record_grain_intake_from_inventory` duplicate-receipt path only. `organization_government_runtime.py` is a shared fourth-wave boundary. A notified B in `docs/v2-coordination/comms/2026-11-28-thread-a.md` under the project lead's continuing cross-domain authorization. M3-3 remains in progress; `integration` was not modified.
