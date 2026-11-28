# M3-3 Organization Work Contribution Replay Receipt Validation

## Change

Code/test commit `0863c824` routes `OrganizationAuthority.accept_production_work_contribution` retries through `replay_duplicate` before the existing organization, source-evidence, causation, and correlation checks. Previously, duplicate recovery searched receipt IDs for any resolvable matching event, so appending a missing event ID still returned `committed=True`. TDD RED reproduced this result. The retry now rejects the corrupt receipt with `organization_work_contribution_idempotency_key_reused` and leaves the event-store snapshot unchanged.

The exact retry contract permits a new command ID. Validation therefore checks durable transaction/event consistency without pinning the original command ID.

No event schema, payload, command contract, or storage-core behavior changed.

## Verification

- Python `3.12.2`; SQLite `3.43.1`; `app.__file__` resolved under the A worktree backend.
- Focused work-contribution acceptance and public project-step tests returned `16 passed, 2 warnings`.
- Registered selection returned `selected=1 problems=0 improvements=0`.
- Frozen Ownership, Modifier, Equipment, Inventory, and shared-replay selections returned 24/12/87/56/990 nodes, all with zero problems and improvements.
- P-1 code/test scan covered 62 added lines and returned `patterns-scanned=5 credential-pattern-hits=0`; documentation/selection scan covered 39 staged added lines and returned the same. Raw logs are `p1-code-scan.log` and `p1-docs-final.log` in the raw output directory.
- Full backend suite was not run.
- Raw output: `F:\paralls-verification\thread-a\m3-3-work-contribution-replay-20261128-03\`.

## Status

This closes the `accept_production_work_contribution` receipt-validation path only. `organization_government_runtime.py` is a shared fourth-wave boundary; B was notified in `comms/2026-11-28-thread-a.md`. M3-3 remains in progress; `integration` was not modified.
