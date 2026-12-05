# M3-1 current A-tip registered selections

## Scope and environment

- Tested A commit: `dbb56728e7ab603512d625c00c8ad9be7d101b81` on `thread-a/ownership-bond-followup-20261121`.
- Python: `3.12.2` at `F:\codex-temp\thread-a-python312\Scripts\python.exe`.
- SQLite: `3.43.1`.
- `PYTHONPATH`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`.
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- All run outputs and temporary paths were placed under `F:\paralls-verification\thread-a\m31-current-tip-dbb56728-20261206-01\`.

## Focused interface verification

`python -m pytest -p no:cacheprovider --basetemp <F-drive run>/pytest-tmp -q backend/tests/test_pool_runtime.py backend/tests/test_organization_qualification_runtime.py backend/tests/test_morale_refold_runtime.py backend/tests/test_morale_read_as.py`

Result: `74 passed, 2 warnings in 1.31s`, exit code `0`. The tests cover backward-compatible Pool initialization `event_time`, timestamp persistence and idempotency, hierarchical Organization references, malformed-reference rejection, and Morale refold/read behavior.

Raw environment and pytest output: `focused.log` and `environment.log` in the run directory.

## Registered selection comparison

All 132 `docs/verification/selection/*.json` manifests were compared serially using `docs/verification/absorb-main-3bf3418e/compare_selection.py` at this HEAD. The manifests contain 852 selected-node occurrences. Every manifest exited `0` and returned `problems=0 improvements=0`.

Raw per-manifest logs, comparer results, and `summary.log` are under `F:\paralls-verification\thread-a\m31-current-tip-dbb56728-20261206-01\`.

## Status and limits

- A-side R-B-002/R-B-003 interface behavior and the registered-selection gate are verified at this A tip.
- The bounded integration candidate commits remain `9b7999289b4474f81d5802e134efd62f1803842a` and `9761ce2f836c134dd838a60f94ba70a301b10d4b`, assembled as `81776b2b95aa6e8c970fe001b3efb7c7e489450d`. The candidate branch is already pushed for merge-executor review. This run does not apply it to `integration` or prove B has consumed it.
- M3-1 and M2-2/U7 remain incomplete. The full backend at `04e2b574e07005c8d10fe58d955e19268a8e04aa` returned `11157 passed, 12 failed, 2 skipped, 2 xfailed, 227 warnings`, exit `1`, as recorded separately in `docs/verification/full-backend-04e2b574-20261206.md`.
- Harness `all`, integration application, deployment, live Unreal transport, complete siege, and B's full Morale reader acceptance were not run.
