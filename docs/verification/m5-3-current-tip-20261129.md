# M5-3 current-tip verification

## Baseline

- A branch: `thread-a/ownership-bond-followup-20261121`
- Code and docs tip: `3d81875fe9cb0b6a989feee3606bbb81090e515e`
- Python: `F:/codex-temp/thread-a-python312/Scripts/python.exe`, version `3.12.2`
- SQLite: `3.43.1`
- `app.__file__`: `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`
- Run output: `F:/paralls-verification/thread-a/m5-3-platform-event-current-tip-20261129-01/`
- The pre-run worktree had only the pre-existing untracked `Godot/` directory.

## Verified

At the exact tip above:

| Check | Result |
|---|---|
| Package migration, schema registry, and M6-5 package-consumer tests | `223 passed, 6 warnings`, exit 0 |
| M5-3 frozen selection | `selected=23 problems=0 improvements=0` |
| Ownership frozen selection | `selected=24 problems=0 improvements=0` |
| Modifier frozen selection | `selected=12 problems=0 improvements=0` |
| Equipment frozen selection | `selected=87 problems=0 improvements=0` |
| Inventory frozen selection | `selected=56 problems=0 improvements=0` |
| shared-replay frozen selection | `selected=990 problems=0 improvements=0` |

Raw pytest output is `pytest.log`; comparator summaries are `m5-3.log` and `frozen-*.log` in the run directory. Per-batch manifests and invocation records are retained under each selection directory. `git diff --check` returned exit 0 before this evidence update.

## Not verified

- The tests and selections do not verify a production deployment or an authoritative source for package pins, archive directories, or Gate numeric values.
- No complete siege run, live Unreal transport, or backend full suite was run for this check.
- `pack.migrated` remains an L4 platform control-plane event. No gameplay Owner was added.
- M5-3 remains in progress pending deployment-owned world context, initial package pins, archive locations, trusted hashes, and production startup/replay evidence.
