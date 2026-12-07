# M1-5 Process current A-tip verification

## Baseline and environment

- A branch: `thread-a/ownership-bond-followup-20261121`
- Tested revision: `bd0f8000` (`docs`-only change after the current runtime tip)
- Python: `3.12.2`, from `F:/codex-temp/paralls-g0-py312/Scripts/python.exe`
- SQLite: `3.43.1`
- `app.__file__`: `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`
- `PYTHONPATH`: `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend`
- Raw output: `F:/paralls-verification/thread-a/m1-5-current-a-tip-20261208-01/`

## Verified

The focused Process suite ran:

```text
F:/codex-temp/paralls-g0-py312/Scripts/python.exe -m pytest -q backend/tests/test_production_process_adapter.py backend/tests/test_process_runtime.py backend/tests/test_m1_5_process_terminal_owner_receipts.py
95 passed, 2 warnings in 1.42s
```

The registered production Process selection returned:

```text
selected=39 problems=0 improvements=0
```

The registered temporal Process selection returned:

```text
selected=15 problems=0 improvements=0
```

Both selections used `docs/verification/absorb-main-3bf3418e/compare_selection.py`. The output directories are `production-selection/` and `temporal-selection/` below the raw output path.

## Scope and remaining gaps

This verifies the current A-tip Process adapter, temporal projection, checkpoint compatibility and terminal receipt vectors at the stated depth. It does not complete M1-5. Authoritative production tick and exit namespaces, scheduler ownership, catch-up/pause/handoff policy, durable domain scheduling, Pool settlement and remaining domain lifecycle adoption remain open. No scheduler values or domain facts were inferred.

No full backend, Harness `all`, deployment, live Unreal transport or complete siege was run for this unit. The result is current A-tip evidence, not integration evidence and not a claim that Architecture v2 or U7/U9 is complete.

## Conclusion level

- Focused Process tests: **已验证**
- Registered Process selections: **已验证**
- M1-5 production scheduling and complete temporal migration: **未完成**
- Full backend, Harness `all`, deployment, live Unreal and siege: **未运行**
