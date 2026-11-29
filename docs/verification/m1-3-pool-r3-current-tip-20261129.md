# M1-3 Pool R3 current-tip applicability result

Date: 2026-11-29

## Decision

The migration specification defines R3 as equal state digests after checkpoint deletion. The Morale Pool consumer has no checkpoint writer, reader, persisted projection cache, or checkpoint argument. For this consumer, checkpoint deletion has no applicable state to remove. Its recovery path is a full rebuild from the durable Pool event stream, so U5 R3 is verified by exercising that path across SQLite close and reopen and comparing the canonical digest. This does not claim that a persisted checkpoint was physically deleted.

## Verification

- Branch: `thread-a/ownership-bond-followup-20261121`.
- Code HEAD: `5272959c5e9a696ab945dda7b92f8ad23157865a`.
- Python: `3.12.2` from `F:\codex-temp\thread-a-python312\Scripts\python.exe`.
- SQLite: `3.43.1`.
- `PYTHONPATH`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`.
- Import: `app.__file__ = F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Output directory: `F:\paralls-verification\thread-a\m1-3-r3-applicable-20261129-01\`.

The focused command was:

```powershell
$env:PYTHONPATH='F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend'
& 'F:\codex-temp\thread-a-python312\Scripts\python.exe' -B -m pytest -q -p no:cacheprovider --basetemp 'F:\paralls-verification\thread-a\m1-3-r3-applicable-20261129-01\pytest-temp' --junitxml 'F:\paralls-verification\thread-a\m1-3-r3-applicable-20261129-01\morale-r3-junit.xml' 'backend/tests/test_morale_refold_runtime.py::test_morale_pool_rebuild_digest_matches_after_durable_reopen_without_checkpoint'
```

Result: `1 passed, 2 warnings in 0.32s`.

The `compare_selection.py` runs used `docs/verification/selection/m1-3-pool.json` plus the frozen manifests in `docs/verification/absorb-main-3bf3418e/`. Results were `selected=36 problems=0 improvements=0` for M1-3, and `24/12/87/56/990` selected with zero problems and improvements for Ownership, Modifier, Equipment, Inventory, and shared-replay respectively. Raw summaries and per-node outputs are in the output directory above.

## Status

- Verified: R3's applicable full-replay path for the Morale Pool consumer, with equal canonical digest after durable reopen.
- Not performed: physical deletion of a persisted Pool checkpoint. The Pool consumer has no checkpoint to delete.
- Not run: full backend suite.
- M1-3 remains in progress. U1 Owner declaration/classification, U6 external consumer inventory, U7 subject-facing reader, U9 post-freeze probe, and production Pool scheduling/content remain open or dependent on other milestones.
- `integration` was not modified.
