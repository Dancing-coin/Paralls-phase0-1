# M3-3 Presence v2 impact-source receipt validation

Date: 2026-11-29

## Defect and change

`SiegePhysicalInputAuthority._valid_impact_source` previously accepted a v2 Gate impact event when `transaction_owns_event` returned true. That check did not validate the complete durable idempotency result. A truncated receipt with an empty committed-event vector therefore allowed a signed Presence assessment to be committed.

The reader now validates the impact transaction with `replay_duplicate`, checks the expected v2 event type and command/transaction identity, and requires the referenced impact event to be in the validated event vector. Invalid impact evidence is rejected before the Presence write. Event schemas, payloads, and storage-core code were not changed.

## Verification

- Code/test commit: `0d8a7e3d9a54f62fb3ad3b1e984dd64790623d9f`.
- TDD RED: `test_v2_presence_rejects_incomplete_impact_receipt_without_writing` failed because the incomplete receipt was accepted and Presence committed. Raw output: `F:\paralls-verification\thread-a\m3-3-presence-v2-source-red-20261129-01\red.log`.
- The regression passed after the fix: `1 passed, 2 warnings`. Raw output: `F:\paralls-verification\thread-a\m3-3-presence-v2-source-green-20261129-01\green.log`.
- Focused Facility/Presence, physical-input, M6-5 siege, and Place tests returned `83 passed, 6 warnings`, exit `0`. Command: `python -B -m pytest -q -p no:cacheprovider --basetemp <F-drive-run> backend/tests/test_facility_gate_layered_runtime.py backend/tests/test_siege_physical_input_runtime.py backend/tests/test_m6_5_siege_runtime.py backend/tests/test_place_passability_runtime.py`. Raw output: `F:\paralls-verification\thread-a\m3-3-presence-v2-source-focused-20261129-01\focused.log`.
- Registered selections: M1-3 Pool `36/0/0`; M3-3 Facility/Presence `5/0/0`; M3-3 physical-input `3/0/0`; M6-5 Facility integrity `5/0/0`; M6-5 layered impact gate `26/0/0`; M6-5 Presence passability `6/0/0`.
- Frozen selections Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990` selected nodes, each with `problems=0 improvements=0`.
- Selection and environment output: `F:\paralls-verification\thread-a\m3-3-presence-v2-source-final-20261129-01\`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` verified there.
- P-1 scanned 165 added code, test, and staged documentation/selection lines across five credential-pattern families: `credential_pattern_hits=0`. Raw output: `F:\paralls-verification\thread-a\m3-3-presence-v2-source-final-20261129-01\p1-final.log`.
- Full backend suite was not run. `origin/integration` remained at `810a46c1` during verification.

## Status

This closes the truncated v2 impact-source receipt path in Presence validation only. M3-3 remains in progress; broader repository replay coverage and full backend regression are not claimed.
