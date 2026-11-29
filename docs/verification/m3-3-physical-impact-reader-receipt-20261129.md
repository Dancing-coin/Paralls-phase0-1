# M3-3 physical-input receipt validation at Facility impact reader

Date: 2026-11-29

## Defect and change

`FacilityGateLayeredAuthority.apply_signed_impact` obtains a signed impact through `gate_impact_event_v2`. The shared `_receipt_event` reader verified the event type, transaction ownership, payload digest, and signature, but did not validate the durable idempotency result's complete event vector, sequence range, or resulting stream revisions. A damaged committed result could therefore be accepted as authority to write Facility durability facts.

`_receipt_event` now validates the event's durable transaction receipt with `replay_duplicate` before parsing and returning any legacy or v2 impact or Presence input event. Existing event-type, receipt digest, signature, source, and revision checks remain. No event schema, event payload, Owner declaration, or storage-core change was made.

## Verification

- Baseline: A branch HEAD `2d0c5da0622f6369ec7456c2726d4015a8bbb14c`; Python `3.12.2`; SQLite `3.43.1`; `app.__file__` was `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- TDD RED: `python -m pytest backend/tests/test_facility_gate_layered_runtime.py::test_layered_impact_rejects_an_incomplete_physical_input_receipt_without_writes -q` returned `1 failed`. The damaged `resulting_stream_revisions` result still allowed Facility durability writes. Raw output: `F:\paralls-verification\thread-a\m3-3-physical-impact-reader-red-20261129-01\pytest-red.log`.
- Focused: `python -m pytest backend/tests/test_siege_physical_input_runtime.py backend/tests/test_facility_gate_layered_runtime.py backend/tests/test_facility_integrity_runtime.py backend/tests/test_place_passability_runtime.py -q` returned `51 passed, 6 warnings`, exit `0`. Raw output: `F:\paralls-verification\thread-a\m3-3-physical-impact-reader-focused-20261129-01\pytest-focused.log`.
- Registered selections: M3-3 physical input `4/0/0`; M6-5 layered impact `27/0/0`.
- Frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections returned `24/12/87/56/990`, each with `problems=0 improvements=0`.
- Selection outputs and logs: `F:\paralls-verification\thread-a\m3-3-physical-impact-reader-selections-20261129-01\`.
- P-1 five-family scan of staged additions returned `patterns-scanned=5 credential-pattern-hits=0`; no match required hashing or public-status classification. Final scan output: `F:\paralls-verification\thread-a\m3-3-physical-impact-reader-selections-20261129-01\p1-final.log`.
- Full backend suite was not run. `origin/integration` remained `810a46c1249918c09b42fa1fe0c12d7d784579d2` during verification.

## Status

This increment validates durable physical-input receipts before consumers use them, including Facility impact application. It does not complete repository-wide M3-3 replay coverage or M6-5. Full backend, production Gate values, deployment, live Unreal transport, and complete siege execution remain unverified.
