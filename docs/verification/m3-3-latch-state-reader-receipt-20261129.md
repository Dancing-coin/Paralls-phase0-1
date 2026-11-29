# M3-3 layered Facility latch-state reader receipt validation

Date: 2026-11-29

## Defect and change

`FacilityGateLayeredAuthority._latch_state` used `transaction_owns_event` to accept persisted machine transition events and then read their transaction's condition adjustment. That confirmed the Owner principal but not the complete durable idempotency receipt. A damaged latch result could still be used as trusted current Facility state.

The reader now validates the full transaction receipt with `replay_duplicate` before using its condition events. Invalid or incomplete receipts retain the existing `facility_gate_latch_history_invalid` failure. No event schema, payload, Owner declaration, or storage-core code changed.

## Verification

- Baseline: A branch HEAD `bc4872f1d3d4181039f71068ba9f163eec56b807`; Python `3.12.2`; SQLite `3.43.1`; `app.__file__` was `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- TDD RED: `python -m pytest backend/tests/test_facility_gate_layered_runtime.py::test_layered_impact_rejects_corrupt_latch_source_receipt -q` returned `1 failed` because the damaged resulting-revision vector was accepted by `_latch_state`. Raw output: `F:\paralls-verification\thread-a\m3-3-latch-state-reader-red-20261129-02\pytest-red.log`.
- Focused: `python -m pytest backend/tests/test_facility_gate_layered_runtime.py backend/tests/test_siege_physical_input_runtime.py -q` returned `40 passed, 6 warnings`, exit `0`. Raw output: `F:\paralls-verification\thread-a\m3-3-latch-state-reader-focused-20261129-01\pytest-focused.log`.
- Registered M6-5 layered impact selection returned `29/0/0`.
- Frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, each with `problems=0 improvements=0`.
- Selection outputs and logs: `F:\paralls-verification\thread-a\m3-3-latch-state-reader-selections-20261129-01\`.
- P-1 five-family scan of staged additions returned `patterns-scanned=5 credential-pattern-hits=0`; no match required hashing or public-status classification. Final scan output: `F:\paralls-verification\thread-a\m3-3-latch-state-reader-selections-20261129-01\p1-final.log`.
- Full backend suite was not run. `origin/integration` remained `810a46c1249918c09b42fa1fe0c12d7d784579d2` during verification.

## Status

This increment closes incomplete durable receipt acceptance in Facility latch-state reconstruction. It does not complete repository-wide M3-3 replay coverage or M6-5. Full backend, production Gate values, deployment, live Unreal transport, and complete siege execution remain unverified.
