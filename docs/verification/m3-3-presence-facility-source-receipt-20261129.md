# M3-3 Presence facility-source receipt validation

Date: 2026-11-29

## Defect and change

`SiegePhysicalInputAuthority._valid_impact_source` trusted a Facility idempotency result when it only reported `committed=True`. It used that result's stream revisions without verifying the transaction or committed event vector. A corrupted result with an empty `committed_event_ids` list could therefore pass source validation and persist a signed Presence assessment.

The source check now validates the Facility result through `replay_duplicate`, including its transaction, command, idempotency record, event references, event count, and revision range. Invalid or missing Facility receipts make the Presence source invalid. No event type, payload, schema, or physical-damage behavior changed.

## TDD and verification

The regression test creates a real signed impact and Facility transaction, truncates the stored Facility receipt's event list, then submits a signed Presence assessment. Before the fix it failed because the Presence input was committed. The original RED output is `F:/paralls-verification/thread-a/m3-3-facility-source-receipt-red-20261129-01/red.log`.

Environment: Python `3.12.2`, SQLite `3.43.1`, and `app.__file__ = F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.

Focused Facility/Presence, physical-input, M6-5 and Place tests returned `81 passed, 6 warnings in 3.79s`, exit 0. The command was:

```powershell
$env:PYTHONPATH = 'F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend'
$env:TEMP = 'F:\paralls-verification\thread-a\m3-3-facility-source-receipt-green-20261129-01\temp'
$env:TMP = $env:TEMP
$env:TMPDIR = $env:TEMP
& 'F:\codex-temp\thread-a-python312\Scripts\python.exe' -B -m pytest -q -p no:cacheprovider --basetemp 'F:\paralls-verification\thread-a\m3-3-facility-source-receipt-green-20261129-01\pytest-temp' backend/tests/test_facility_gate_layered_runtime.py backend/tests/test_siege_physical_input_runtime.py backend/tests/test_m6_5_siege_runtime.py backend/tests/test_place_passability_runtime.py
```

The registered facility/presence selection returned `5/0/0`; physical-input returned `1/0/0`. Frozen selections returned Ownership `24/0/0`, Modifier `12/0/0`, Equipment `87/0/0`, Inventory `56/0/0`, and shared-replay `990/0/0`. Raw output is under `F:/paralls-verification/thread-a/m3-3-facility-source-receipt-selections-20261129-01/`.

Full backend was not run. M3-3 remains in progress; this closes one A-owned source-validation path only. `integration` was not modified.
