# M3-3 Soul Life source receipt validation

Date: 2026-11-29

## Defect and change

`SoulLifeSourceReader` checked linked transaction events and most durable result fields, but omitted the result `command_id` comparison. A malformed LifeState receipt still returned `alive`, and a malformed linked Presence receipt still authorized the LifeState read.

The reader now calls the shared `replay_duplicate` validator for both LifeState and linked source receipts. The existing principal checks, error codes, event schemas, payloads, and storage core are unchanged.

Code/test commit: `5e7e34ab3e55a9ff73adf064bc33f86edc5d6ec1`.

## Environment

- Python `3.12.2`: `F:\codex-temp\thread-a-python312\Scripts\python.exe`.
- SQLite `3.43.1`.
- `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`.
- `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- All verification output and temporary files were written on F:.

## Verification

- TDD RED: the new LifeState command-id mismatch test failed with `Failed: DID NOT RAISE ValueError`. Raw output: `F:\paralls-verification\thread-a\m3-3-soul-life-receipt-red-20261129-01\pytest-red.log`.
- Focused: `backend/tests/test_soul_life_sources.py` returned `7 passed, 2 warnings`. Raw output: `F:\paralls-verification\thread-a\m3-3-soul-life-receipt-green-20261129-01\pytest.log`.
- Registered M3-3 Soul source selection returned `selected=2 problems=0 improvements=0`; existing M3-3 R2 selection returned `9/0/0`.
- Frozen selections returned Ownership/Modifier/Equipment/Inventory/shared-replay `24/12/87/56/990`, each with zero problems and improvements. Selection output: `F:\paralls-verification\thread-a\m3-3-soul-life-selections-20261129-01\`.
- Full backend command `python -B -m pytest -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\m3-3-soul-life-full-20261129-01\pytest-tmp backend/tests` returned `10,892 passed, 12 failed, 2 skipped, 2 xfailed, 227 warnings`, exit `1`, in `1427.26s`. Five failures match the preceding full run at `9d48ab68`: tokenizer dependency, Godot task45, `test_cold_ready`, recovery measurement, and Task8. Seven `test_population_harness_evidence` cases failed because the nested temporary path exceeded the supported Windows path length under the deep `TMPDIR` used for this run. The raw full log remains unchanged at `F:\paralls-verification\thread-a\m3-3-soul-life-full-20261129-01\pytest-full.log`.
- Re-running those seven nodes with short F-drive temporary roots (`F:\t\a29\tmp` and `F:\t\a29\pytest`) returned `7 passed, 2 warnings`, exit `0`. Raw output: `F:\paralls-verification\thread-a\m3-3-soul-life-env-recheck-20261129-01\pytest.log`.
- `git diff --check` passed. The code/test commit was P-1 scanned across five credential-pattern families with `patterns-scanned=5 credential-pattern-hits=0`; final documentation and branch-delta scan is recorded with the follow-up evidence commit.

## Status

This closes the identified Soul Life reader receipt paths. Repository-wide M3-3 and M6-5 remain in progress. The full backend command exited nonzero and is not a pass. Production Gate tuning and deployment, live Unreal transport, and complete siege execution remain unverified. `integration` was not modified.
