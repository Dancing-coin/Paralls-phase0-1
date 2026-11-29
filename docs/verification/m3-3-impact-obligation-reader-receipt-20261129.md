# M3-3 impact-gate obligation rebuild receipt validation

Date: 2026-11-29

## Defect and change

`rebuild_impact_gate_obligations` treated event ownership as sufficient evidence when reconstructing Gate impact, Facility, Presence-input, and Place steps. For a Gate impact whose indexed durable result had an incomplete stream-revision vector, the projector still created an open obligation. Such an obligation could incorrectly drive recovery and present an invalid input as authoritative.

The projector now validates each candidate event against its full durable idempotency receipt through `replay_duplicate` and includes it only when the event appears in the validated committed-event vector. The event schema and payload remain unchanged. No storage-core code was modified.

## Verification

- Baseline: A branch HEAD `d89b9ea01e6493797065c48ac5252b6f504bfdea`; Python `3.12.2`; SQLite `3.43.1`; `app.__file__` was `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- TDD RED: `python -m pytest backend/tests/test_facility_gate_layered_runtime.py::test_impact_gate_rebuild_ignores_an_incomplete_impact_receipt -q` returned `1 failed`. The damaged impact still appeared as an obligation. Raw output: `F:\paralls-verification\thread-a\m3-3-impact-obligation-reader-red-20261129-01\pytest-red.log`.
- Focused: `python -m pytest backend/tests/test_facility_gate_layered_runtime.py backend/tests/test_siege_physical_input_runtime.py backend/tests/test_place_passability_runtime.py -q` returned `48 passed, 6 warnings`, exit `0`. Raw output: `F:\paralls-verification\thread-a\m3-3-impact-obligation-reader-focused-20261129-01\pytest-focused.log`.
- Registered M6-5 layered impact selection returned `28/0/0`.
- Frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, each with `problems=0 improvements=0`.
- Selection outputs and logs: `F:\paralls-verification\thread-a\m3-3-impact-obligation-reader-selections-20261129-01\`.
- P-1 five-family scan of staged additions returned `patterns-scanned=5 credential-pattern-hits=0`; no match required hashing or public-status classification. Final scan output: `F:\paralls-verification\thread-a\m3-3-impact-obligation-reader-selections-20261129-01\p1-final.log`.
- Full backend suite was not run. `origin/integration` remained `810a46c1249918c09b42fa1fe0c12d7d784579d2` during verification.

## Status

This increment closes incomplete durable receipt acceptance in the M6-5 checkpoint obligation projector. It does not complete repository-wide M3-3 replay coverage or M6-5. Full backend, production Gate values, deployment, live Unreal transport, and complete siege execution remain unverified.
