# Organization qualification canonical-stream cutover and EventSchema registry compatibility

Date: 2026-12-11

## Scope and worktree boundary

- A worktree: `F:/codex-temp/paralls-v2-thread-a-bond-20261121`.
- Branch: `thread-a/ownership-bond-followup-20261121`.
- Local HEAD: `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`.
- Upstream: `origin/thread-a/ownership-bond-followup-20261121` at `8db04b050e647b19bd8bba01fd75ff3398ec6a21`; local branch is behind 8.
- `origin/integration`: `cd79102589670d64ac8d8b342dd91673c4d710e3`.
- Worktree is mixed and dirty. The implementation and tests in this record are uncommitted worktree state, not an isolated commit, clean checkout, remote branch, or integration result.
- Python `3.12.2`, SQLite `3.43.1`; `app.__file__` is `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`.
- The approved EventSchema rule permits only additive registrations while preserving every stored `(event_type, schema_version, schema_digest)`. No commit, push, merge, or ref update was performed.

## Implementation inspected

`backend/app/gameplay/event_store.py` accepts a supplied registry on snapshot or durable-database reopen only when its registry schema version matches the saved registry and every saved registration remains present with the same digest. The comparison is additive and rejects changed historical digests. On the first committed append under the expanded registry, `_write_delta` writes the expanded registry snapshot inside the same database transaction as the event batch.

Organization qualification keeps `gameplay.organization.membership_qualification_recorded@1` and the old per-key streams readable. New v2 qualification and cutover events are written to the canonical Organization collection stream. The first write for a key atomically appends a cutover marker and qualification event. The reader validates the frozen legacy prefix, marker, collection stream, receipts and revisions, and returns `unknown` on inconsistent state. This is a runtime migration slice. The Organization Owner declaration, qualification FactType Pack, Resolver contract, and production command route remain open.

The focused regression selection was expanded from 32 to 37 nodes to include legacy-database additive reopen/migration, atomic cutover dual-read, durable additive reopen and first-write registry persistence, changed historical digest rejection, and snapshot additive reopen.

## Verification evidence

Commands ran with `PYTHONPATH` set to this A worktree's `backend`, `PYTHONDONTWRITEBYTECODE=1`, and pytest temp roots under `F:/pv/a-org-qualification-event-registry-additive-20261211-01`.

| Scope | Command/result | Evidence |
|---|---|---|
| EventSchema registry module | `python -m pytest -q backend/tests/test_gameplay_event_schema_registry.py` → `22 passed, 2 warnings`, exit 0 | `F:/paralls-verification/thread-a/a-org-qualification-event-registry-additive-20261211-01/event-schema-registry-full.log` |
| Organization qualification module | `python -m pytest -q backend/tests/test_organization_qualification_runtime.py` → `43 passed, 2 warnings`, exit 0 | `F:/paralls-verification/thread-a/a-org-qualification-event-registry-additive-20261211-01/organization-qualification.log` |
| Frozen Organization qualification selection, extended to 37 nodes | `compare_selection.py` → `selected=37 problems=0 improvements=0`, exit 0 | `F:/paralls-verification/thread-a/a-org-qualification-event-registry-additive-20261211-03/`; command output `F:/paralls-verification/thread-a/a-org-qualification-event-registry-additive-20261211-01/organization-selection-extended.log` |
| Pre-extension selection check | 32-node manifest → `selected=32 problems=0 improvements=0`, exit 0 | `F:/paralls-verification/thread-a/a-org-qualification-event-registry-additive-20261211-02/`; command output `F:/paralls-verification/thread-a/a-org-qualification-event-registry-additive-20261211-01/organization-selection.log` |

Focused tests and the selection are current mixed A-worktree evidence. The selection run did not execute the full backend or Harness `all`. The previous backend full run remains `11488 passed, 3 failed, 2 skipped, 2 xfailed`, exit 1, as recorded in `a-goal2-full-current-20261211.md`. No new full-suite result is claimed here.

## Status and remaining gaps

- **Workspace-verified:** additive registry reopen/read/append/reopen behavior; unchanged historical digest rejection; in-memory snapshot restore; Organization legacy history and durable cutover dual-read; 37-node selection.
- **Static review:** registry additions preserve existing schema entries; removals and digest changes fail the subset check. At the time of the initial 37-node run, digest-change rejection was exercised and registration-removal rejection had not yet been run; H-A-777 below closes that test gap.
- **Not verified:** clean checkout, isolated commit, remote branch, integration, deployment bootstrap, checkpoint/tail qualification reconstruction, production Organization command route, full backend after this unit, Harness `all`, and M8.
- **Worktree artifacts:** pytest basetemp roots created for these runs remain under `F:/pv/a-org-qualification-event-registry-additive-20261211-01`; they were not removed. No D-drive output was configured by these test commands.

## Follow-up: removed historical registration rejection

The accepted rule is strictly additive, so a separate regression now proves that a candidate registry missing any saved registration cannot reopen the database. Exact node `test_durable_store_rejects_removed_registration_from_saved_schema_registry` returned `1 passed, 2 warnings`, exit 0. The full EventSchema registry test module after this addition returned `23 passed, 2 warnings`, exit 0. The Organization qualification selection now contains 38 nodes and returned `selected=38 problems=0 improvements=0`, exit 0.

Raw output is in `F:/paralls-verification/thread-a/a-org-qualification-event-registry-additive-20261211-01/removed-registration.log`, `event-schema-registry-final.log`, and `organization-selection-final.log`. Selection artifacts are in `F:/paralls-verification/thread-a/a-org-qualification-event-registry-additive-20261211-04/`. This adds test coverage only; production behavior is unchanged. The 22-node and 37-node results above are the earlier pre-follow-up runs.

