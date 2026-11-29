# M3-3 LifeState source receipt validation

Date: 2026-11-29

## Defect and change

`CanonicalLifeStateAuthority._source_owned` checked that a source event appeared in a transaction owned by the expected principal. It did not validate the durable idempotency result. A damaged `resulting_stream_revisions` vector on either the case-death confirmation or its terminal source was accepted, allowing the LifeState writer to proceed from an incomplete source receipt.

The reader now validates the durable result with `replay_duplicate` and requires the source event ID in its committed event list. Invalid confirmation and terminal receipts reject before the LifeState write. The regression verifies both damaged-source cases leave the exported store snapshot unchanged.

Code/test commit: `677a30ac9dba0dc6a129ed0e7f26ddb676f2f9c1`.

## Environment

- Python `3.12.2`: `D:\Temp\paralls-g0-py312\Scripts\python.exe`.
- SQLite `3.43.1`.
- `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`.
- `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Pytest temporary files and raw verification output were on F:.

## Verification

- P-1 scan of documentation additions and the complete branch delta from `origin/thread-a/ownership-bond-followup-20261121` each returned `patterns-scanned=5 credential-pattern-hits=0`. Raw outputs: `F:/paralls-verification/thread-a/m3-3-life-state-source-p1-docs-20261129-01/p1-docs-scan.log` and `F:/paralls-verification/thread-a/m3-3-life-state-source-p1-branch-20261129-01/p1-branch-scan.log`.

- TDD RED: `python -m pytest backend/tests/test_life_state_case_death_caller.py::test_case_death_rejects_incomplete_source_receipt_without_writing -q` returned `2 failed, 2 warnings` before the fix. Both parametrized cases accepted the damaged source receipt. Raw output: `F:\paralls-verification\thread-a\m3-3-life-state-source-red-20261129-02\pytest-red.log`.
- Focused: `python -m pytest backend/tests/test_life_state_case_death_caller.py backend/tests/test_action_consequence_boundaries.py -q` returned `57 passed, 2 warnings`, exit `0`. Raw output: `F:\paralls-verification\thread-a\m3-3-life-state-source-focused-20261129-01\pytest-focused.log`.
- The M3-3 world-death selection returned `1/0/0`. Frozen Ownership, Modifier, Equipment, Inventory, and shared-replay selections returned `24/12/87/56/990` selected nodes, all with zero problems and improvements. Raw selection data: `F:\paralls-verification\thread-a\m3-3-life-state-source-{registered,ownership,modifier,equipment,inventory,shared-replay}-20261129-01\`.
- Full backend: `10,895 passed, 5 failed, 2 skipped, 2 xfailed, 227 warnings`, exit `1`, in `1288.34s`. The five failures were `test_all_22_repaired_budgets_equal_fixed_official_usage`, `test_task45_headless_probe_observes_shared_path_and_contact_contract`, `test_cold_ready`, `test_recovery_owner_probe_measures_original_startup_before_full_oracle`, and `test_task8_headless_registry_probe_resolves_profiles_and_blocks_rejected_registration`. These are the same five nodes in the preceding full run at `25e78206` (`10,893 passed`); no new failing node appeared. Raw output: `F:\paralls-verification\thread-a\m3-3-life-state-source-full-20261129-01\pytest-full.log`.
- P-1 scan of staged code/test additions returned `patterns-scanned=5 credential-pattern-hits=0`. Raw output: `F:\paralls-verification\thread-a\m3-3-life-state-source-p1-code-20261129-01\p1-code-scan.log`.
- `git diff --cached --check` passed before the code/test commit.

## Status

This increment validates case-death confirmation and terminal source receipts. It does not close repository-wide M3-3 replay coverage or M6-5. Full backend is not a pass. Production Gate values remain unconfigured because no authoritative deployment profile was supplied; `.env.example` remains demo-only. Deployment, live Unreal transport, and a complete siege execution remain unverified. `integration` was not modified.
