# M1-5 Process current A-tip revalidation

## Baseline and environment

- A branch: `thread-a/ownership-bond-followup-20261121`
- Tested HEAD: `09eb8e783680a660c999115aaf9b3043e719542c`
- Python `3.12.2`, SQLite `3.43.1`
- `app.__file__`: `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`
- The run set `PYTHONPATH` to this checkout's `backend`. Raw output is under `F:/paralls-verification/thread-a/m1-5-process-current-tip-20261206-01/`.

## Verified

- The Production Process adapter focused suite returned `183 passed, 2 warnings in 3.55s`, exit `0`. Raw log: `focused.log`.
- The registered `m1-5-production-process-adapter.json` selection collected and ran 39 nodes, all passed. The comparator summary was `selected=39 problems=0 improvements=0`, exit `0`. Raw log: `selection.json/batch-0000.log`; structured results: `selection.json/batch-0000/results.json`.
- The selection currently executes 39 nodes although prior evidence describes a 28-node manifest. This report records the observed collected count. The selection command used `docs/verification/absorb-main-3bf3418e/compare_selection.py`.
- Environment details are in `environment.log`. Both `focused-exit.txt` and `selection-exit.txt` contain `0`.

## Scope and remaining work

These runs verify the current A-tip Production Process adapter paths and its registered selection. They do not complete M1-5. The task ledger still identifies missing authoritative tick and exit namespaces, scheduler ownership and dispatch, catch-up/pause/handoff policy, durable temporal domain instances, package migrations, Pool settlement, and remaining domain lifecycle adoption. Status still needs its domain-authoritative Pool target, cadence, and exit conditions. These inputs require architecture/domain-owner decisions and are not inferred from demo configuration.

No full backend suite, frozen five-selection suite, Harness `all`, deployment, live Unreal transport, or complete siege was run for this unit. The latest full-backend result remains the separate failed combined-worktree run documented in H-A-500. No integration or main ref changed.

## Conclusion level

Focused and registered Process selection: verified at the stated depth. M1-5 overall and Architecture v2: incomplete.
