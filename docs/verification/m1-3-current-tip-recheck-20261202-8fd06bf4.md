# M1-3 Pool/Morale current A-tip recheck

Date: 2026-12-02

## Baseline and environment

- Branch: `thread-a/ownership-bond-followup-20261121`.
- HEAD: `8fd06bf46a6143802baf3290f144438fd6fdf83d`.
- Python: `3.12.2` (`F:\codex-temp\thread-a-python312\Scripts\python.exe`).
- SQLite: `3.43.1`.
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Raw output: `F:\paralls-verification\thread-a\m1-3-current-tip-20261202-8fd06bf4\`.
- Existing untracked `Godot/` and `backend/0` were left untouched.

## Focused tests

Ran from the A worktree root with `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`, Python bytecode disabled, and pytest temporary files under the F-drive run directory.

```powershell
F:\codex-temp\thread-a-python312\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\m1-3-current-tip-20261202-8fd06bf4\pytest-temp backend/tests/test_pool_runtime.py backend/tests/test_morale_refold_runtime.py backend/tests/test_owner_declaration_registry.py backend/tests/test_gameplay_event_schema_registry.py backend/tests/test_m6_5_siege_runtime.py
```

Raw result: `98 passed, 6 warnings`, exit `0`.

## Selection comparisons

The domain-owner and five frozen selections completed with zero differences.

| Selection | Selected | Problems | Improvements | Exit |
|---|---:|---:|---:|---:|
| M1-3 Pool domain owner | 1 | 0 | 0 | 0 |
| Frozen Ownership | 24 | 0 | 0 | 0 |
| Frozen Modifier | 12 | 0 | 0 | 0 |
| Frozen Equipment | 87 | 0 | 0 | 0 |
| Frozen Inventory | 56 | 0 | 0 | 0 |
| Frozen Shared Replay | 990 | 0 | 0 | 0 |

The registered `docs/verification/selection/m1-3-pool.json` selection was attempted with the same comparator. Its 49-node manifest contains stale parameterized node IDs. The current pytest collection reports `test_owner_declaration_rejects_invalid_classification_or_patterns[changes4-owner_no_invariants]` and `test_owner_declaration_rejects_write_patterns_that_overlap_its_denies`, while the manifest requests the pre-change IDs. The comparator therefore returned `selected=49 problems=41 improvements=0` after collecting zero nodes. This is a selection-manifest collection mismatch, not a runtime test failure, and the M1-3 Pool selection is **unverified** for this run.

Raw selection logs, results, and the failed collection record are under `F:\paralls-verification\thread-a\m1-3-current-tip-20261202-8fd06bf4\`.

## Status and limits

- **Verified:** focused Pool/Morale, Owner declaration, schema, and siege tests; M1-3 domain-owner selection; frozen Ownership, Modifier, Equipment, Inventory, and shared-replay selections at A HEAD `8fd06bf4`.
- **Static or diagnostic:** the stale M1-3 Pool selection manifest was identified by its current collection mismatch. No selection file was changed in this recheck.
- **Not verified:** the registered M1-3 Pool selection until its node IDs are refreshed, full backend, Harness all, subject-facing Pool/Morale `read_as`, M1-5 temporal scheduling and production content, production Gate values, deployment, live Unreal transport, and complete siege execution.

M1-3 remains in progress. This recheck does not close U1-U11 or establish Architecture v2 completion. No runtime, schema, registry, storage-core, shared-boundary, `integration`, `main`, or external documentation repository files were changed.
