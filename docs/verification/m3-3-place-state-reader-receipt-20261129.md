# M3-3 Place state reader receipt validation

Date: 2026-11-29

## Defect and change

`PlacePassabilityAuthority.state` reconstructed passability history after checking only `transaction_owns_event`. That established the Presence principal but did not validate the complete durable idempotency result. A damaged `resulting_stream_revisions` vector was therefore accepted and exposed as current Place state. This state controls whether later assessments are transitions or same-state confirmations.

The reader now reuses `_valid_source_receipt`, which validates the transaction and full committed-event result through `replay_duplicate`. Invalid history raises the existing `place_passability_history_invalid` error. No event schema, payload, Owner declaration, or storage-core code changed.

Code/test commit: `7b250500129e2f3d608c1ffc9e6c4dcd7fabf9ee`.

## Environment

- Python `3.12.2`: `D:\Temp\paralls-g0-py312\Scripts\python.exe`.
- SQLite `3.43.1`.
- `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`.
- `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Pytest temporary files and raw verification output were on F:.

## Verification

- TDD RED: `python -m pytest backend/tests/test_place_passability_runtime.py::test_place_state_rejects_incomplete_durable_receipt -q` returned `1 failed` because the damaged receipt did not raise. Raw output: `F:\paralls-verification\thread-a\m3-3-place-state-reader-red-20261129-01\pytest-red.log`.
- Focused: `python -m pytest backend/tests/test_place_passability_runtime.py backend/tests/test_m6_5_siege_runtime.py backend/tests/test_siege_physical_input_runtime.py -q` returned `63 passed, 6 warnings`, exit `0`. Raw output: `F:\paralls-verification\thread-a\m3-3-place-state-reader-focused-20261129-01\pytest-focused.log`.
- Registered selections returned M3-3 Facility/Presence `7/0/0`, M3-3 physical input `4/0/0`, M6-5 Place output `3/0/0`, M6-5 Presence passability `8/0/0`, and M6-5 layered impact `29/0/0` (`selected/problems/improvements`).
- Frozen Ownership, Modifier, Equipment, Inventory, and shared-replay selections returned `24/12/87/56/990` selected nodes, all with zero problems and improvements. Selection output directories: `F:\paralls-verification\thread-a\m3-3-place-state-reader-{m3-selection,physical-selection,place-selection,presence-selection,layered-selection,ownership,modifier,equipment,inventory,shared-replay}-20261129-01\`.
- Full backend: `10,893 passed, 5 failed, 2 skipped, 2 xfailed, 227 warnings`, exit `1`, in `1297.95s`. The five failures were `test_all_22_repaired_budgets_equal_fixed_official_usage`, `test_task45_headless_probe_observes_shared_path_and_contact_contract`, `test_cold_ready`, `test_recovery_owner_probe_measures_original_startup_before_full_oracle`, and `test_task8_headless_registry_probe_resolves_profiles_and_blocks_rejected_registration`. These are the same five nodes recorded by the preceding A full run at `25e78206`; no new failing node appeared. Raw output: `F:\paralls-verification\thread-a\m3-3-place-state-reader-full-20261129-01\pytest-full.log`.
- P-1 scan of staged code/test additions returned `patterns-scanned=5 credential-pattern-hits=0`. Raw output: `F:\paralls-verification\thread-a\m3-3-place-state-reader-p1-code-20261129-01\p1-code-scan.log`.
- P-1 scan of staged documentation additions and the complete branch delta from `origin/thread-a/ownership-bond-followup-20261121` each returned `patterns-scanned=5 credential-pattern-hits=0`. Raw outputs: `F:\paralls-verification\thread-a\m3-3-place-state-reader-p1-docs-20261129-01\p1-docs-scan.log` and `F:\paralls-verification\thread-a\m3-3-place-state-reader-p1-branch-20261129-01\p1-branch-delta.log`.

## Status

This increment closes incomplete receipt acceptance in Place state reconstruction. It does not close repository-wide M3-3 replay coverage or M6-5. Full backend is not a pass. Production Gate values, deployment, live Unreal transport, and a complete siege execution remain unverified. `integration` was not modified.
