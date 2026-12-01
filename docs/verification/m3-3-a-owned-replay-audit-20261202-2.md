# M3-3 A-owned replay audit follow-up — 2026-12-02

## Scope

This is a narrow follow-up audit at A tip `e88bdc7e`. It checks the A-owned gameplay runtimes and the previously registered population activation replay boundary for direct idempotency reads that could bypass receipt validation. It does not claim M3-3 completion.

## Environment and fresh verification

- Worktree: `F:/codex-temp/paralls-v2-thread-a-bond-20261121`
- Branch: `thread-a/ownership-bond-followup-20261121`
- HEAD: `e88bdc7e`
- Python: `3.12.2` from `D:/Temp/paralls-g0-py312/Scripts/python.exe`
- SQLite: `3.43.1`
- `app.__file__`: `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`
- Raw verification directory: `F:/paralls-verification/thread-a/m3-3-a-owned-replay-audit-20261202-2/`

Command:

```text
PYTHONPATH=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend
D:/Temp/paralls-g0-py312/Scripts/python.exe -m pytest -q backend/tests/test_population_activation_presence_service.py backend/tests/test_population_activation_sources.py backend/tests/test_population_presence_replay_participant.py
```

Raw result: `41 passed, 1 xfailed, 2 warnings`, exit code `0`.

## Static call-site scan

Command:

```text
rg -n "get_by_idempotency\(" backend/app/gameplay/ownership_runtime.py backend/app/gameplay/credential_runtime.py backend/app/gameplay/land_right_runtime.py backend/app/gameplay/adventure_basic_reference.py backend/app/gameplay/adventure_basic_closure.py backend/app/population_continuity/activation_presence.py backend/app/population_continuity/activation_sources.py backend/app/population_continuity/activation.py
```

Observed call sites:

- `activation_sources.py:174` reads the persisted receipt and checks the source batch, transaction, event, and revision vector before returning a replay result.
- `activation.py:263` validates an existing activation through `_existing_commit_matches` before returning `duplicate_replayed`.
- `activation.py:444` is the pending retry path and delegates result recovery to `replay_duplicate`, including transaction and event-vector checks.
- `activation_presence.py:156` reads the resource handoff receipt, then `_resource_receipt_matches` validates committed status, transaction identity, receipt completeness, event count, event type, schema, visibility, stream, actor, world, timeline, and resource set.

No `get_by_idempotency` call was found in the A-owned gameplay files `ownership_runtime.py`, `credential_runtime.py`, `land_right_runtime.py`, `adventure_basic_reference.py`, or `adventure_basic_closure.py`.

## Classification

- **已验证** — the focused population activation/presence/replay tests passed on the current A tip, and the import path, Python, and SQLite versions were checked.
- **仅静态** — the call-site classification above. It is an audit of the observed implementation and does not prove unlisted callers or B-owned/common-boundary paths.
- **仍未覆盖** — B-owned positive Morale/Presence `GameplayReadAs`, selector/session binding, historical `as_of_tick`, cross-role/cross-faction isolation, expiry/revocation/unknown, durable reopen, checkpoint plus tail replay reader validation, production Gate values, full backend, Harness all, deployment, live Unreal transport, and complete siege.

## Decision

No production code change was warranted by this scan. The next M2-2/U7 implementation remains B-owned reader wiring against the already delivered A contracts `dc2add1c`, `900945b0`, and `2d38f923`.
