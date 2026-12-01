# M2-2 authoritative input contracts and current-tip diagnostics

## Baseline

- Worktree: `F:\codex-temp\paralls-v2-thread-a-bond-20261121`
- Branch: `thread-a/ownership-bond-followup-20261121`
- HEAD: `b297ef9b1935d2aa822b2e3cf2448bbe0bc1ac30`
- Python: `3.12.2` from `D:\Temp\paralls-g0-py312\Scripts\python.exe`
- SQLite: `3.43.1`
- `PYTHONPATH`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- New raw output: `F:\paralls-verification\thread-a\a-tip-authoritative-contracts-direct-20261201-e132711bb12c\`

## Direct focused verification

Command, run from the A worktree root:

```powershell
$env:PYTHONPATH='F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend'
$env:TEMP='F:\paralls-verification\thread-a\a-tip-authoritative-contracts-direct-20261201-e132711bb12c\temp'
$env:TMP=$env:TEMP
& 'D:\Temp\paralls-g0-py312\Scripts\python.exe' -m pytest -q --basetemp 'F:\paralls-verification\thread-a\a-tip-authoritative-contracts-direct-20261201-e132711bb12c\pytest-temp' `
  backend/tests/test_pool_runtime.py `
  backend/tests/test_morale_refold_runtime.py `
  backend/tests/test_organization_qualification_runtime.py `
  backend/tests/test_facility_integrity_runtime.py `
  backend/tests/test_facility_gate_layered_runtime.py `
  backend/tests/test_place_passability_runtime.py `
  backend/tests/test_siege_physical_input_runtime.py `
  backend/tests/test_presence_owner_admission.py `
  backend/tests/test_population_presence_replay_participant.py
```

Raw result: `130 passed, 6 warnings in 6.33s`, exit code 0. It rechecks the Pool/Morale consumers, Organization historical qualification, Facility/Production source, Place passability, signed Presence input, and replay participant tests at this A tip.

## Registered selection diagnostics

The separate registered-selection sweep in `F:\paralls-verification\thread-a\m3-1-current-tip-20261201-d9cf6a5f0b534ea1aa15cab68b18401c\` recorded three nonzero comparisons:

| Selection | Selected | Problems | Diagnostic |
|---|---:|---:|---|
| `m1-3-pool.json` | 49 | 41 | Comparator reported `passed -> missing` for selected test nodes absent from the frozen baseline collection. |
| `m2-2-facility-presence-source-contract.json` | 112 | 115 | Comparator reported `passed -> missing` for selected test nodes absent from the frozen baseline collection. |
| `m2-2-organization-qualification.json` | 31 | 32 | Comparator reported `passed -> missing` for selected test nodes absent from the frozen baseline collection. |

Each selection log begins with `PROBLEM batch 0: collection mismatch or error`. These results are **unverified baseline comparisons**. They do not establish a current-code failure or a zero-difference comparison. The direct focused run above verifies the selected current-tip tests independently.

The same prior verification directory recorded frozen Ownership/Modifier/Equipment/Inventory/shared-replay results of `24/12/87/56/990`, each with zero problems and improvements. Those are distinct frozen groups and do not resolve the three registered-selection baseline mismatches.

## Full backend collection attempt

The prior `full-backend.log` in that directory records collection stopping at `scripts/verification/tests/test_motion_profile_contract.py` because the interpreter used by that command resolved imports through `D:\python\Lib` and could not import `jsonschema`. The output is a failed collection attempt, not a backend test result. It does not invalidate the direct Python 3.12.2 run above, and the full backend remains unverified.

## M2-2 handoff status

- **Verified at current tip:** A-owned Organization qualification and Facility/Production-to-Presence input tests listed above.
- **Previously delivered by A:** `qualification_at`, `gameplay.organization.membership_qualification_recorded@1`, Facility source revision/event-time contract, and Presence passability source contract. See `m2-2-organization-qualification-20261201.md` and `m2-2-facility-presence-source-contract-20261201.md`.
- **B-owned and still outstanding:** positive Morale/Presence `GameplayReadAs`, selector evaluation, cross-role/cross-faction isolation, historical reads and expiry through the subject-facing reader, and checkpoint + tail reader verification.
- **Not established here:** M2-2/U7 completion, full backend success, production Gate values, Harness all, deployment, live Unreal transport, or complete siege.

This evidence does not claim M2-2/U7 or Architecture v2 completion.
