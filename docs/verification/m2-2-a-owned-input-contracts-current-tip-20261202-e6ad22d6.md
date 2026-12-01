# M2-2 A-owned input contracts at current tip

## Scope

This is a current-tip recheck of the A-owned historical input contracts for Organization qualification and Facility/Production to Presence. It is merged-state evidence for the A-owned input boundary. It does not implement or verify the B-owned positive `GameplayReadAs` reader or close M2-2/U7.

## Environment

- Worktree: `F:\codex-temp\paralls-v2-thread-a-bond-20261121`
- Branch: `thread-a/ownership-bond-followup-20261121`
- HEAD: `e6ad22d6f54250a47f7228ea3ee81fb42fbcdf0f`
- Python: `3.12.2` from `D:\Temp\paralls-g0-py312\Scripts\python.exe`
- SQLite: `3.43.1`
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- Raw output: `F:\paralls-verification\thread-a\m2-2-input-contracts-e6ad22d6-20261202-rerun\`

## Command and result

With `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`:

```text
D:\Temp\paralls-g0-py312\Scripts\python.exe -m pytest -q backend/tests/test_organization_qualification_runtime.py backend/tests/test_facility_integrity_runtime.py backend/tests/test_facility_gate_layered_runtime.py backend/tests/test_place_passability_runtime.py backend/tests/test_presence_owner_admission.py backend/tests/test_population_presence_replay_participant.py backend/tests/test_world_replay_checkpoint_application.py
```

Raw result:

```text
118 passed, 6 warnings in 26.02s
exit_code=0
```

## Coverage classification

- **Verified**: Organization qualification validity windows, faction/role and revision reconstruction, authoritative tick boundaries, Facility/Production breach and passability inputs, Presence admission, population presence replay participation, checkpoint application, Python/import path, and SQLite version.
- **Static only**: The handoff from these A-owned inputs into the B-owned `GameplayReadAs` reader, based on source and coordination-file inspection.
- **Not covered**: Morale/Presence positive `GameplayReadAs`, selector and session binding, cross-role/cross-faction reads, historical `as_of_tick` subject reads, expiry/revocation/unknown reader behavior, durable reopen, checkpoint + tail reader validation, full backend, Harness all, production Gate values, live Unreal transport, and complete siege.

This evidence confirms the A-owned inputs remain available to B. It does not establish M2-2/U7 completion or Architecture v2 completion.
