# M2-2 Facility initialization event-time propagation

## Scope

This slice adds an optional, backward-compatible `event_time: int | None = None` to `FacilityIntegrityAuthority.initialize` and `FacilityGateLayeredAuthority.initialize`, forwarding it to the existing `PoolAuthorityService.initialize` path. It preserves existing callers, event types, payloads, Owner identity, and storage APIs. The change supplies historical ticks for Facility/Production initialization facts used by Presence reconstruction.

## Environment

- Worktree: `F:\codex-temp\paralls-v2-thread-a-bond-20261121`
- Branch: `thread-a/ownership-bond-followup-20261121`
- Python: `3.12.2` from `F:\codex-temp\paralls-g0-py312\Scripts\python.exe`
- SQLite: `3.43.1`
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- `integration` and `main` were not modified.

## TDD evidence

The new tests first failed with the expected missing-interface errors.

```text
TypeError: FacilityIntegrityAuthority.initialize() got an unexpected keyword argument 'event_time'
TypeError: FacilityGateLayeredAuthority.initialize() got an unexpected keyword argument 'event_time'
```

The final focused command was:

```powershell
$env:PYTHONPATH='F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend'
D:\python\python.exe -m pytest backend/tests/test_facility_integrity_runtime.py backend/tests/test_facility_gate_layered_runtime.py -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\facility-init-event-time-focused-final-20261205-01\pytest-tmp
```

Result: `32 passed, 5 warnings`, exit code 0. Raw output: `F:\paralls-verification\thread-a\facility-init-event-time-focused-final-20261205-01\pytest.log`.

The first post-change invocation reported three fixture setup errors because its requested `--basetemp` parent did not exist. After creating the dedicated F: directory, the same focused command passed. This is an environment setup issue, not a test failure.

## Selection evidence

The five applicable M6-5 selections were run with `docs/verification/absorb-main-3bf3418e/compare_selection.py` against this worktree. Each returned zero problems and improvements.

| Selection | selected | problems | improvements |
|---|---:|---:|---:|
| `m6-5-facility-integrity.json` | 5 | 0 | 0 |
| `m6-5-impact-gate-layered-execution.json` | 29 | 0 | 0 |
| `m6-5-presence-passability.json` | 8 | 0 | 0 |
| `m6-5-gate-profile-contract.json` | 19 | 0 | 0 |
| `m6-5-production-wiring.json` | 6 | 0 | 0 |

Raw outputs: `F:\paralls-verification\thread-a\facility-init-event-time-selections-20261205-01\`.

## Changed files

- `backend/app/gameplay/facility_integrity_runtime.py`
- `backend/app/gameplay/facility_gate_layered_runtime.py`
- `backend/tests/test_facility_integrity_runtime.py`
- `backend/tests/test_facility_gate_layered_runtime.py`

## Status

- **已验证**: optional event-time propagation and persistence through both Facility initialization entry points, focused Facility regression, and five relevant M6-5 selections.
- **仅静态**: no new production dispatcher was introduced. Existing Presence readers can consume the persisted event envelope time through their current replay paths.
- **未运行**: full backend, Harness `all`, deployment, live Unreal transport, and complete siege. This slice does not close M2-2/U7 or M6-5 as a whole.


## Post-commit verification

- Python F:\codex-temp\paralls-g0-py312\Scripts\python.exe reported version 3.12.2; SQLite reported 3.43.1; pp.__file__ resolved to this A worktree.
- Re-ran the focused command on commit c22797616f6a560177daa7d98f329dbe7ebf082c with a new F: basetemp. Result: 32 passed, 6 warnings, exit code 0.
