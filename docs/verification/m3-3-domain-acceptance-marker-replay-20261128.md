# M3-3 Domain Acceptance Marker Replay Receipt Validation

## Change

Commit `d9d3f92e` routes the generic Domain Acceptance Marker's source-event recovery path through `replay_duplicate`. The old path found a committed marker event, located its transaction, then returned the indexed idempotency result after checking only correlation ID. A corrupt committed-event vector could therefore still produce a successful retry.

The new regression adds a missing event ID to a successful marker receipt and retries the same intent. The retry now returns the existing `domain_acceptance_marker_idempotency_key_reused` failure without changing the store snapshot. RED reproduced `committed=True` before the fix. No schema, event payload, command contract, or storage-core behavior changed.

## Verification

- Python `3.12.2`; SQLite `3.43.1`; `app.__file__` resolved under the A worktree backend.
- Domain Acceptance Marker, closed generic family contract, and grain-intake tests returned `37 passed, 2 warnings` with Python 3.12.2.
- Registered marker replay selection returned `selected=1 problems=0 improvements=0`.
- Frozen Ownership, Modifier, Equipment, Inventory, and shared-replay selections returned `24/0/0`, `12/0/0`, `87/0/0`, `56/0/0`, and `990/0/0`.
- Frozen Ownership, Modifier, Equipment, Inventory, and shared-replay selection logs were freshly captured for this code commit at `F:\paralls-verification\thread-a\m3-3-domain-acceptance-marker-replay-20261128-04\`; totals were 24/12/87/56/990, all `problems=0 improvements=0`. The registered marker selection returned `selected=1 problems=0 improvements=0`.
- Focused pytest output is `F:\paralls-verification\thread-a\m3-3-domain-acceptance-marker-replay-20261128-04\pytest-focused.log`; selection logs and per-batch artifacts are in the same directory.
- P-1 code/test scan covered 108 added lines across five credential-pattern families and returned `patterns-scanned=5 credential-pattern-hits=0`. Documentation/selection scan covered 39 staged added lines and returned the same result. Raw outputs: `F:\paralls-verification\thread-a\m3-3-domain-acceptance-marker-replay-20261128-04\p1-scan-final.log` and `F:\paralls-verification\thread-a\m3-3-domain-acceptance-marker-replay-20261128-04\p1-docs-final.log`. `git diff --check` passed.
- Full backend suite was not run.
- A prior malformed pytest invocation referenced a nonexistent test path and exited 4 before collection; it is retained at `F:\paralls-verification\thread-a\m3-3-domain-acceptance-marker-replay-20261128-01\`. The successful fresh run and all comparison outputs are under `F:\paralls-verification\thread-a\m3-3-domain-acceptance-marker-replay-20261128-04\`.

## Status

This closes the generic Domain Acceptance Marker source-event recovery path only. `organization_government_runtime.py` is a shared fourth-wave boundary, covered by the project's continuing cross-domain authorization. M3-3 remains in progress; `integration` was not modified.
