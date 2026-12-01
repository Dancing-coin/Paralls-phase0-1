# M2-2 authoritative input contracts current-tip verification

## Baseline

- Worktree: `F:\\codex-temp\\paralls-v2-thread-a-bond-20261121`
- Branch: `thread-a/ownership-bond-followup-20261121`
- HEAD: `5c3c49ecae66e97339d636a3eaeeab36a737ee9d`
- Python: `3.12.2` from `D:\\Temp\\paralls-g0-py312\\Scripts\\python.exe`
- SQLite: `3.43.1`
- `app.__file__`: `F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend\\app\\__init__.py`
- Raw output: `F:/paralls-verification/thread-a/m2-2-input-contracts-current-tip-5c3c49ec-20261201-01/`

## Current-tip verification

Command, with `PYTHONPATH` set to the current A worktree backend:

```text
D:\\Temp\\paralls-g0-py312\\Scripts\\python.exe -m pytest -q backend/tests/test_organization_qualification_runtime.py backend/tests/test_facility_gate_layered_runtime.py backend/tests/test_place_passability_runtime.py backend/tests/test_siege_physical_input_runtime.py
```

Result: `82 passed, 6 warnings in 3.34s`, exit code `0`.

The run covers Organization qualification history, Facility/Production source and revision inputs, Presence passability chain, signed input, receipt/replay, rejection zero-write paths, idempotent replay, and durable reopen tests present in the selected files.

## Remaining scope

- Verified: the two authoritative input contracts and their focused writer, replay, rejection, and durable-reopen behavior.
- Static only: cross-domain reader inventory and the intended `GameplayReadAs`接线 points.
- Unverified: B-owned positive `GameplayReadAs` for Morale and Presence, selector evaluation, cross-role/cross-faction reads, expired qualification, qualification checkpoint plus tail replay, production Gate values, full backend, Harness all, deployment, live Unreal transport, and complete siege.
- M2-2/U7 and Architecture v2 remain incomplete. No result from this focused run is a full-suite or integration claim.
