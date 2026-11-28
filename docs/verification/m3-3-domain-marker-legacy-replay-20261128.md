# M3-3 Legacy Domain Acceptance Marker Replay Receipt Validation

## Change

Code/test commit `6751d3d9` validates the durable receipt on the `package_registry=None` source-event recovery path in `OrganizationAuthority.settle_domain_acceptance_marker`. Previously, it found the related transaction and idempotency result, then returned that result after checking correlation only. TDD RED reproduced a receipt with an appended missing event ID returning `committed=True`. The path now runs `replay_duplicate` and confirms the recovered marker event belongs to the validated receipt before returning it. The corrupt retry rejects with `idempotency_key_reused` and no writes.

The generic package-registry adapter was fixed separately in `d9d3f92e`. This increment covers the legacy fallback only. No event schema, payload, command contract, or storage-core behavior changed.

## Verification

- Python `3.12.2`; SQLite `3.43.1`; `app.__file__` resolved under the A worktree backend.
- Focused Domain Acceptance Marker and grain-intake tests returned `22 passed, 2 warnings`.
- Registered selection returned `selected=1 problems=0 improvements=0`.
- Frozen Ownership, Modifier, Equipment, Inventory, and shared-replay selections returned 24/12/87/56/990 nodes, all with zero problems and improvements.
- P-1 code/test scan covered 69 added lines and returned `patterns-scanned=5 credential-pattern-hits=0`; documentation/selection scan covered 38 staged added lines and returned the same. Raw logs are `p1-code-scan.log` and `p1-docs-final.log` in the raw output directory.
- Full backend suite was not run.
- Raw output: `F:\paralls-verification\thread-a\m3-3-domain-marker-legacy-replay-20261128-03\`.

## Status

This closes only the legacy marker recovery path. `organization_government_runtime.py` is a shared fourth-wave boundary; B was notified in `comms/2026-11-28-thread-a.md`. M3-3 remains in progress; `integration` was not modified.
