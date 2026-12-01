# M1-3 Pool selection refresh

Date: 2026-12-02

The registered M1-3 Pool selection was refreshed after the current test collection changed in commit `767b0c00`. The update only records the current parameterized node IDs and adds the invariant-overlap regression already covered by the focused test run. No runtime code or persisted event contract changed.

## Verification

- Branch: `thread-a/ownership-bond-followup-20261121`
- HEAD: `0ecfb2ff30c948a8d942026aebf69d04dbe87d22`
- Python: `3.12.2` (`F:\codex-temp\thread-a-python312\Scripts\python.exe`)
- `PYTHONPATH`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- Command: `python -B docs/verification/absorb-main-3bf3418e/compare_selection.py --repo F:\codex-temp\paralls-v2-thread-a-bond-20261121 --selection docs/verification/selection/m1-3-pool.json --output F:\paralls-verification\thread-a\m1-3-current-tip-20261202-0ecfb2ff\m1-3-pool`
- Raw result: `selected=50 problems=0 improvements=0`, exit `0`.
- Raw output: `F:\paralls-verification\thread-a\m1-3-current-tip-20261202-0ecfb2ff\`.

The prior focused run at the same code tip returned `98 passed, 6 warnings`. The prior current-tip recheck recorded the stale 49-node manifest and its collection mismatch. This refresh resolves that manifest-only issue.

## Status

- **Verified:** refreshed M1-3 Pool selection with 50 nodes and zero comparator differences.
- **Not covered:** full backend, Harness all, M1-5 temporal scheduling and production content, production Gate values, deployment, live Unreal transport, complete siege, and Architecture v2 completion.
