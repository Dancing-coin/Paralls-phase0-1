# M3-1 OwnerCommitBuilder current A-tip verification

Date: 2026-12-02

## Baseline and environment

- Worktree: `F:\codex-temp\paralls-v2-thread-a-bond-20261121`
- Branch: `thread-a/ownership-bond-followup-20261121`
- HEAD: `5c4b628358da9a094b5f6d61510a9ed386f898de`
- Python: `3.12.2` from `D:\Temp\paralls-g0-py312\Scripts\python.exe`
- SQLite: `3.43.1`
- `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- Raw output root: `F:\paralls-verification\thread-a\m3-1-current-a-tip-20261202-5c4b6283\`

## Verified

Focused OwnerCommitBuilder consumer command returned `64 passed, 2 warnings`, exit code 0. Raw log: `focused.log`.

Frozen selections via `docs/verification/absorb-main-3bf3418e/compare_selection.py` returned the following.

| Selection | Result |
|---|---|
| ownership | `selected=24 problems=0 improvements=0` |
| modifier | `selected=12 problems=0 improvements=0` |
| equipment | `selected=87 problems=0 improvements=0` |
| inventory | `selected=56 problems=0 improvements=0` |
| shared-replay | `selected=990 problems=0 improvements=0` |

Raw outputs are under the run root, with shared-replay in `shared-replay-rerun/`.

## Scope

This is current merged-state slice evidence. It does not prove all M3-1 unit requirements or Architecture v2 completion. Full backend, Harness all, production Gate values, deployment, live Unreal transport, complete siege, and remaining M3-1 gate criteria were not run. No integration or main branch was modified.

## Conclusion

M3-1 current-tip focused consumers and the five frozen selections passed. M3-1 remains `待门禁` pending project gate review.
