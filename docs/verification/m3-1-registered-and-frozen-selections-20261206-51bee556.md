# M3-1 registered and frozen selection verification

## Scope and environment

- A branch: `thread-a/ownership-bond-followup-20261121`.
- Documentation tip during verification: `51bee5560b3ab02f1ab1fc670e5963a0260989ce`.
- `backend/` and `packs/` are unchanged from the previously tested M3-1 code tip `04ad9e7235992e2283ed292b4f83e42d8984a65e`.
- Python: `F:\codex-temp\paralls-g0-py312\Scripts\python.exe`, version `3.12.2`.
- SQLite: `3.43.1`.
- `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`.
- `app.__file__=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- All output was written under `F:\paralls-verification\thread-a\`.

## Registered selection set

- Command: `compare_selection.py` was run serially once for every JSON manifest under `docs/verification/selection/`.
- Manifest count: `133`.
- Selected-node occurrences: `859`.
- Result for every manifest: exit `0`, `problems=0`, `improvements=0`.
- Raw logs and comparer outputs: `F:\paralls-verification\thread-a\m31-registered-20261206-51bee556-01\`.

## Frozen absorb-main selections

- `ownership`: `selected=24 problems=0 improvements=0`.
- `modifier`: `selected=12 problems=0 improvements=0`.
- `equipment`: `selected=87 problems=0 improvements=0`.
- `inventory`: `selected=56 problems=0 improvements=0`.
- `shared-replay`: `selected=990 problems=0 improvements=0`.
- Total: `1,169` selected nodes, all comparer runs exit `0`.
- Raw logs and comparer outputs: `F:\paralls-verification\thread-a\m31-frozen-20261206-51bee556-01\`.

## Gate status and limits

- **已验证**: environment identity, all 133 registered selections, and all five frozen selections.
- **本轮未重跑**: focused M3-1 test suite. Earlier executed evidence at `04ad9e72` recorded `202 passed, 2 warnings` and dedicated M3-1 selection `selected=7 problems=0 improvements=0`.
- **未通过**: the latest full backend evidence remains `5 failed, 11164 passed, 2 skipped, 2 xfailed`, exit `1`, at code-equivalent tip `49a900dd`. Failures are documented in `docs/verification/full-backend-current-tip-20261206-49a900dd.md`.
- **未运行**: Harness `all`, integration application, deployment, live Unreal transport, and complete siege.
- This evidence does not declare M3-1, M2-2/U7, or Architecture v2 complete.
