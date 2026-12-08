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
- Still open: M1-1 U1/U2/U4/U5/U7/U8 are not closed by this focused run. In particular, this run does not provide a formal Ownership rule pack, a complete Bond FactType declaration and deviation register, complete R1/R2/R3 evidence, a subject-facing Bond read classification, or full backend/Harness acceptance. U9 full baseline and U10/U11 remain as recorded in the existing slice evidence.

No runtime or test source changed for this verification. No integration, main, or B ref changed.

The five-pattern P-1 scan over the four documentation files to be committed returned `patterns-scanned=5 credential-pattern-hits=0`.
