# M2-2 A-owned input contracts current-tip recheck (2026-12-02)

## Scope

This run rechecks the A-owned Organization historical qualification and Facility/Production to Presence input contracts requested by B. It does not implement or verify the B-owned positive `GameplayReadAs` reader, selector, session binding, or U7 replay behavior.

## Environment

- Worktree: `F:\codex-temp\paralls-v2-thread-a-bond-20261121`
- Branch: `thread-a/ownership-bond-followup-20261121`
- HEAD: `9bfd5ebc4bce6798a275e9e77d7985ac309d0daf`
- Python: `3.12.2` from `D:\Temp\paralls-g0-py312\Scripts\python.exe`
- SQLite: `3.43.1`
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- Raw output directory: `F:\paralls-verification\thread-a\m2-2-a-owned-input-contracts-current-tip-20261202-9bfd5ebc`

## Command

From the A worktree root, with `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend` and `TEMP`/`TMP` set to the raw output directory:

```text
D:\Temp\paralls-g0-py312\Scripts\python.exe -c "import sqlite3,app; print(...)"
D:\Temp\paralls-g0-py312\Scripts\python.exe -m pytest -q backend/tests/test_organization_qualification_runtime.py backend/tests/test_facility_integrity_runtime.py backend/tests/test_facility_gate_layered_runtime.py backend/tests/test_place_passability_runtime.py backend/tests/test_presence_owner_admission.py backend/tests/test_population_presence_replay_participant.py backend/tests/test_world_replay_checkpoint_application.py
```

## Result

```text
118 passed, 6 warnings in 26.09s
exit code 0
```

The run covers Organization qualification validity windows, faction/role and revision reconstruction, authoritative tick boundaries, Facility/Production breach and passability inputs, Presence admission, population presence replay participation, and checkpoint application. The result is A-owned input-contract evidence only. B still needs to consume these contracts in the positive `GameplayReadAs` path and validate cross-role/cross-faction isolation, historical `as_of_tick`, expiry/revocation/unknown, durable reopen, and checkpoint + tail replay.

## Classification

- **Verified**: A-owned focused test suite, environment and import path.
- **Static only**: The contract handoff to B-owned `GameplayReadAs` remains based on source and coordination-file inspection.
- **Not covered**: Full backend, Harness all, production Gate values, live Unreal transport, complete siege, and B-owned U7 reader behavior.
