# M1-3 Pool R3 checkpoint applicability recheck

Date: 2026-11-29

## Finding

`PoolProjector.rebuild` reconstructs Pool state from the complete Pool event stream. It has no checkpoint input, and the Pool runtime does not create, read, or delete persisted projection checkpoints. The durable Pool regression confirms that the event-store snapshot has an empty `projection_checkpoints` collection, then closes and reopens SQLite, rebuilds Pool state from the event stream, and compares its canonical digest with the pre-close projection.

Ruling: for Pool's implemented recovery path, checkpoint-free durable replay is the applicable recovery behavior because Pool has no persisted checkpoint producer or consumer. Adding a checkpoint only in a test would introduce a state path that production Pool does not use. The existing regression therefore verifies recovery when no checkpoint exists. It does **not** exercise physical deletion of a persisted Pool checkpoint. If the migration gate interprets R3 literally as requiring an existing checkpoint to be deleted, Pool R3 and U5 remain partial until an approved production checkpoint contract exists.

## Verification

- A branch: `thread-a/ownership-bond-followup-20261121`, HEAD `49a4731aec3114edcf6f14191ee28ae37af93ec8`.
- Python: `D:\Temp\paralls-g0-py312\Scripts\python.exe`, version `3.12.2`.
- SQLite: `3.43.1`.
- `PYTHONPATH`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`.
- Import check: `app.__file__ = F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Focused Pool and Morale command: `python -B -m pytest -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\m1-3-pool-r3-applicability-20261129-02\pytest-temp backend/tests/test_pool_runtime.py backend/tests/test_morale_refold_runtime.py`.
- Result: `26 passed, 2 warnings in 0.58s`, exit 0. Warnings are the existing Starlette/httpx and AnyIO deprecations.
- Registered selections: M1-3 Pool `35/0/0`; M1-3 Pool domain owner `1/0/0`; Morale replay `1/0/0`.
- Frozen selections: Ownership/Modifier/Equipment/Inventory/shared-replay `24/12/87/56/990`, all `problems=0 improvements=0`.
- Raw logs and comparison outputs: `F:\paralls-verification\thread-a\m1-3-pool-r3-applicability-20261129-02\`.
- Full backend suite was not run. No code, event contract, or storage-core file changed. `integration` was not modified.

## Status

Verified: Pool state rebuilds from the durable event stream after SQLite reopen with the same canonical digest, and no Pool projection checkpoint exists in the snapshot.

Not verified: physical deletion of a persisted Pool checkpoint. U5 remains partial under a literal reading of R3. M1-3 remains in progress for its other open DoD items.
