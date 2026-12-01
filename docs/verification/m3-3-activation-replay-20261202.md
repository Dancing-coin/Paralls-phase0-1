# M3-3 Population activation replay receipt validation

## Scope

This increment covers `backend/app/population_continuity/activation.py` lifecycle retries for `lock`, `release_lock`, `suspend`, `requeue`, and `record_pending`. It validates persisted idempotency records through the shared `replay_duplicate` helper before returning `duplicate_replayed`.

The file was not listed as A-owned in `BOUNDARIES.md`. The bounded audit was registered in H-A-333 and `comms/2026-12-02-thread-a.md`. The change does not touch the storage core, `integration`, `main`, or the existing untracked `Godot/` and `backend/0` paths.

## Baseline reproduction

At detached baseline `ca3aa654`, a corrupted `resulting_stream_revisions` vector was returned as a committed `duplicate_replayed` receipt by `ProfileActivationAuthority.lock`.

Raw output: `F:/paralls-verification/thread-a/m3-3-activation-replay-20261202/baseline.log`

```text
baseline first_committed=True retry_committed=True retry_status=duplicate_replayed retry_stop=None sequence=1
```

## Change

- `lock` and `release_lock` now construct the expected lifecycle batch and call `replay_duplicate` before returning a duplicate.
- `_lifecycle` applies the same validation to `suspend` and `requeue` retries.
- `record_pending` now validates the durable transaction, event payload and result vector before returning a duplicate.
- A malformed transaction, event vector, result vector, command identity, or event type returns a zero-write rejected `ActivationReceipt` with the shared replay error code.
- A valid duplicate retains the existing `duplicate_replayed` receipt shape and does not append a new event.

## Verification

Environment:

- Python `3.12.2`
- SQLite `3.43.1`
- `app.__file__` resolved to `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`

Focused command:

```text
PYTHONPATH=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend D:/Temp/paralls-g0-py312/Scripts/python.exe -m pytest -q backend/tests/test_population_continuity.py backend/tests/test_character_activation_lease.py --disable-warnings
```

Result: `59 passed, 2 warnings, exit 0`.

The new regression covers `lock`, `release_lock`, `suspend`, and `record_pending`, each with in-memory and durable stores. A corrupted persisted result vector is rejected with zero writes and unchanged global sequence. Raw output is in `F:/paralls-verification/thread-a/m3-3-activation-replay-20261202-final2/focused.log`.

## Status

- **已验证**: the bounded activation receipt cases above, including durable storage and no-write behavior.
- **仅静态**: the wider M3-3 inventory outside this runtime, full backend, frozen selection equivalence, Harness all, production Gate values, deployment, live Unreal transport, and complete siege.
- **未覆盖**: unrelated population runtimes, and B-owned `GameplayReadAs` paths.

This increment does not complete M3-3, M2-2/U7, or Architecture v2.
