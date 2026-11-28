# M3-3 Presence legacy-source receipt validation

Date: 2026-11-29

## Change

The legacy Presence reader previously checked only that a breach event belonged to a Facility transaction. A truncated durable idempotency receipt containing only the breach event could still be trusted, even though the Facility command committed both an adjustment and a threshold-crossing event.

`SiegePhysicalInputAuthority._valid_impact_source` now resolves each source event's transaction and validates the complete durable receipt with `replay_duplicate`. It also requires the referenced event to be in the validated committed-event vector. A signed Presence assessment based on an incomplete Facility receipt is rejected before any write. Event schemas, payloads, physical damage behavior, and storage-core code were not changed.

## Verification

- Code/test commit: `08283bf91b53c494e8efb0bab6b577bbc60e2778`.
- Environment: Python `3.12.2`, SQLite `3.43.1`; `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- TDD RED: the regression failed before the fix because the incomplete receipt was accepted. Original output: `F:\paralls-verification\thread-a\m3-3-presence-legacy-source-red-20261129-01\red.log`.
- Focused command: `python -B -m pytest -q -p no:cacheprovider --basetemp <F-drive-run> backend/tests/test_facility_gate_layered_runtime.py backend/tests/test_siege_physical_input_runtime.py backend/tests/test_m6_5_siege_runtime.py backend/tests/test_place_passability_runtime.py`.
- Fresh focused result: `82 passed, 6 warnings`, exit `0`. Raw output: `F:\paralls-verification\thread-a\m3-3-presence-legacy-source-final-20261129-01\focused.log`.
- Registered selections: M1-3 Pool `36/0/0`; M3-3 Facility/Presence `5/0/0`; M3-3 physical-input `2/0/0`; M6-5 Facility integrity `5/0/0`; M6-5 layered impact gate `26/0/0`; M6-5 Presence passability `6/0/0`.
- Frozen selections: Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990` selected nodes, each with `problems=0 improvements=0`.
- Fresh selection output: `F:\paralls-verification\thread-a\m3-3-presence-legacy-source-final-20261129-01\`. Environment output: `environment.log` in the same directory.
- P-1 scanned 153 added code, test, and staged documentation/selection lines across five credential-pattern families: `credential_pattern_hits=0`. Raw output: `F:\paralls-verification\thread-a\m3-3-presence-legacy-source-final-20261129-01\p1-scan.log`.
- Full backend suite was not run. `origin/integration` was not modified.

## Status

This closes the truncated-receipt acceptance path in the legacy Presence source reader only. M3-3 remains in progress; other repository-wide replay paths and full backend regression remain outside this increment.
