# M1-1 Bond current-tip focused replay evidence

## Scope

This report records a bounded verification run against A branch HEAD `b3e6521098551ffd66eb5fbffbe452dfbfa93ac4`. It supplements the existing M1-1 slice record and does not mark M1-1 complete.

## Environment

- Worktree: `F:/codex-temp/paralls-v2-thread-a-bond-20261121`
- Branch: `thread-a/ownership-bond-followup-20261121`
- Python: `3.12.2` from `F:/codex-temp/paralls-g0-py312/Scripts/python.exe`
- SQLite: `3.43.1`
- `PYTHONPATH`: `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend`
- `app.__file__`: `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`
- `TEMP`, `TMP`, pytest basetemp, and raw output: under `F:/paralls-verification/thread-a/m11-bond-u5-current-b3e65210-20261208-01/`

## Focused test run

The first invocation named nonexistent `backend/tests/test_event_schema_registry.py` and exited `4` before collecting tests. The corrected command used the repository's actual `test_gameplay_event_schema_registry.py` path.

```powershell
$env:PYTHONPATH = 'F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend'
$env:TEMP = 'F:\paralls-verification\thread-a\m11-bond-u5-current-b3e65210-20261208-01\temp'
$env:TMP = $env:TEMP
$env:TMPDIR = $env:TEMP
& 'F:\codex-temp\paralls-g0-py312\Scripts\python.exe' -m pytest -q --basetemp 'F:\paralls-verification\thread-a\m11-bond-u5-current-b3e65210-20261208-01\pytest-temp' `
  backend/tests/test_ownership_runtime.py `
  backend/tests/test_ownership_bond_lifecycle.py `
  backend/tests/test_ownership_bond_temporal_consumer.py `
  backend/tests/test_ownership_checkpoint.py `
  backend/tests/test_owner_runtime_base.py `
  backend/tests/test_gameplay_event_schema_registry.py `
  backend/tests/test_g1_ownership_replay.py
```

Raw result: `101 passed, 6 warnings in 4.07s`, exit `0`. The first command output is retained at `focused-pytest.log`; the corrected output is `focused-pytest-rerun.log`.

## Frozen selections

`docs/verification/absorb-main-3bf3418e/compare_selection.py` was run serially against A's current worktree with the frozen baseline files. The exact outputs were:

| Selection | Selected | Problems | Improvements |
|---|---:|---:|---:|
| `m1-1-bond-expiry.json` | 12 | 0 | 0 |
| frozen Ownership | 24 | 0 | 0 |
| frozen shared-replay | 990 | 0 | 0 |

All commands exited `0`. Raw summaries and batch output are under the run directory, in `selection-bond-expiry.log`, `selection-ownership.log`, and `selection-shared-replay.log` and their matching directories.

## Contract status

- Verified dynamically at this source tip: Bond grant/revoke/transfer/expire/supersede lifecycle tests, legacy title compatibility, event-derived replay, checkpoint restoration and corruption rejection, OwnerRuntimeBase duplicate receipt validation, graph-visible event registration, and the M1-1 expiry selection.
- Static only: Ownership is classified as `stewarded` by the read-only Owner definition. The current code has no Ownership-specific FactType declaration or production Ownership rule pack. The existing `credential_reference` pack declares its credential FactType under Ownership, which does not define a complete Ownership Bond FactType contract.
- Still open after the follow-up below: U1/U2/U7/U8 remain open. This report does not provide a formal Ownership rule pack, a complete Bond FactType declaration and deviation register, a subject-facing Bond read classification, or full backend/Harness acceptance. U9 full baseline and U10/U11 remain as recorded in the existing slice evidence.

For the initial 101-pass verification at `b3e65210`, no runtime or test source changed. No integration, main, or B ref changed.

The initial documentation commit's five-pattern P-1 scan over its four files returned `patterns-scanned=5 credential-pattern-hits=0`.

## U4/U5 follow-up at commit `5b0b54cf`

`backend/app/gameplay/ownership_runtime.py` now calls `OwnerCommitBuilder.build` from `_append_bond_events`. The previous hand-built batch had the same `principal_ref`, command/transaction IDs, event list, stream CAS, pinned revision, and result digest fields. Domain digest shape, `ownership` pin naming, event IDs, and payloads remain caller-defined.

The exact commit was tested in detached worktree `F:/codex-temp/a-bond-builder-u4-verify-5b0b54cf` before that worktree was removed.

- Focused `test_ownership_runtime.py`, `test_ownership_bond_lifecycle.py`, `test_ownership_bond_temporal_consumer.py`, `test_ownership_checkpoint.py`, and `test_owner_runtime_base.py`: `83 passed, 6 warnings`, exit `0`.
- `m1-1-bond-expiry`, frozen Ownership, and frozen shared-replay selections: `12/0/0`, `24/0/0`, and `990/0/0`.
- R1 coverage: exact duplicate Bond retry returns the original receipt shape, including durable SQLite cases in `test_bond_retry_accepts_reordered_json_object_keys`.
- R2 coverage: missing committed event ID, event-count mismatch, missing transaction, and transaction/event JSON mismatch reject in `test_owner_runtime_base.py` and `test_bond_retry_rejects_json_type_mismatch`.
- R3 coverage: `test_ownership_checkpoint_restores_lifecycle_and_legacy_indexes` compares checkpoint-backed and checkpoint-removed rebuilds across memory and SQLite cases, including the resulting projection digest.
- U4 and U5 are bounded verified for these implemented paths. The migration-unit-wide gates remain open.
- Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` were verified at the resulting A source tree. The import resolved to `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`.
- The exact detached worktree was removed after verifying its Git worktree status was clean.

Raw output: `F:/paralls-verification/thread-a/m11-bond-builder-u4-commit-5b0b54cf-20261208-01/`.

## U10 scoped rollback check for `5b0b54cf`

An isolated detached worktree was created at `5b0b54cf`. Temporary revert commit `65f4c49e1bf45801c35cf65c45d15e530afffc33` restored the exact parent tree (`396717445e3483c664c1888a20be67cf889bb5b9`), with no diff against `5b0b54cf`'s parent. The Ownership/Bond/checkpoint/OwnerRuntimeBase focused suite returned `83 passed, 6 warnings` on the reverted tree.

Temporary revert-of-revert commit `4ea6245ba24e7af0a63068cd6f8265ee5010950b` restored the exact `5b0b54cf` tree (`e2351244669ab87fd786103cc0e334eefb8038dd`); the same focused suite returned `83 passed, 6 warnings`. Both temporary commits remained outside A branch history. The detached worktree was removed after its Git status showed no untracked or modified files.

This verifies rollback and reapplication of the single Ownership source-path change in `5b0b54cf`. It does not verify reverting later coordination documents or the M1-1 migration as a whole. Raw outputs are under `F:/paralls-verification/thread-a/m11-bond-builder-u10-undo-5b0b54cf-20261208-01/` and `F:/paralls-verification/thread-a/m11-bond-builder-u10-reapply-5b0b54cf-20261208-01/`.
