# M1-5 Production Process projection source validation

## Change

Commit `df69251738f516d199f2ce9c3ee1977daa22fbb6` limits Process lifecycle observations in `ConstructionProductionProjector` to runs created by the registered `recipe_production@2` descriptor. A lifecycle event that matches the stream and Process ID of a legacy run now raises `production_process_source_conflict` before it can advance the projected source revision vector.

The regression test appends a forged, uncommitted `process_started@1` event alongside a committed legacy recipe run. Before the change, the projector accepted the event. The test now verifies rejection.

## Verification

- Environment was Python `3.12.2`, SQLite `3.43.1`, with `app.__file__` at `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`. `PYTHONPATH`, `TEMP`, `TMP`, `TMPDIR`, and pytest basetemp pointed to F:.
- RED at parent `e5aaf5d5` returned `1 failed, 2 warnings`. The forged lifecycle event was accepted. Raw output is under `F:/paralls-verification/thread-a/m1-5-projector-receipt-red-20261204-01/`.
- The pre-commit focused suite returned `110 passed, 2 warnings`. Exact-commit tests for Production Process adapter, Process runtime, construction run receipts, and closed family contracts returned `118 passed, 2 warnings`. Raw outputs are under `F:/paralls-verification/thread-a/m1-5-projector-receipt-focused-20261204-02/` and `F:/paralls-verification/thread-a/m1-5-projector-receipt-exact-df692517-20261204-01/`.
- Exact-commit registered selections returned Production Process `29/0/0`, Process checkpoint `37/0/0`, and temporal Process `12/0/0`, in `selected/problems/improvements` order.
- Exact-commit frozen selections returned Ownership `24/0/0`, Modifier `12/0/0`, Equipment `87/0/0`, Inventory `56/0/0`, and shared-replay `990/0/0`.
- The first exact-commit shared-replay comparison returned `selected=990 problems=29 improvements=0`. The affected nodes reported Windows `PermissionError` while cleaning SQLite files under a basetemp already used by the focused run. A representative failed node passed with an isolated F: basetemp, and the full shared-replay selection was rerun with a fresh F: basetemp. The fresh run returned `selected=990 problems=0 improvements=0`. Both raw runs are retained under `F:/paralls-verification/thread-a/m1-5-projector-receipt-exact-df692517-20261204-01/`.
- The full backend run was launched from the A worktree at base `e5aaf5d5` with the three code, test, and selection changes that were committed as `df692517`. It returned `4 failed, 11117 passed, 2 skipped, 2 xfailed, 227 warnings` in `1378.43s`, exit code 1. All four failing nodes were rerun from the correctly selected detached parent worktree at `e5aaf5d5` and failed there too. The failures were the missing `tokenizers` dependency, two Godot headless parser probes, and Population `test_cold_ready`. Raw full output is under `F:/paralls-verification/thread-a/m1-5-projector-receipt-full-20261204-02/`; valid parent comparison output is under `F:/paralls-verification/thread-a/m1-5-projector-parent-check-20261204-02/`.
- An initial parent comparison used the A worktree as pytest's current directory while importing the parent worktree. That run was excluded. Its raw output remains under `F:/paralls-verification/thread-a/m1-5-projector-parent-check-20261204-01/`. The later parent run used the parent worktree as its current directory and verified `app.__file__` there.
- Staged code/test and documentation scans checked OpenAI, GitHub, AWS access-key, Slack-token, and private-key-header patterns and found zero hits. Raw outputs are `F:/paralls-verification/thread-a/m1-5-projector-receipt-p1-20261204-01/p1-staged-code-scan.log` and `F:/paralls-verification/thread-a/m1-5-projector-receipt-p1-20261204-02/p1-staged-doc-scan.log`.

## Status

This closes one bounded Production projector provenance case. M1-5 remains in progress. Production scheduler and clock authority, temporal Owner adapters and dispatch, Pool receipt-driven advancement, complete Process family migration, production Gate values, Harness all, deployment, and complete siege remain unverified or incomplete. Architecture v2 remains incomplete.
