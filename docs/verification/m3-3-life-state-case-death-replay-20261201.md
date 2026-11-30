# M3-3 LifeState case-death durable receipt validation

## Baseline and scope

- Branch: `thread-a/ownership-bond-followup-20261121`
- Base revision: `eae6bcfe0a3f4ed7a5353c61786435f9fa94cd99`
- Runtime: Python `3.12.2`, SQLite `3.43.1`, pytest `9.1.1`
- Import check: `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- Change: validate the prior LifeState transaction receipt, event identity, revisions, payload digest, and pinned input revisions before reporting a duplicate case-death/alive write as committed. A malformed or mismatched receipt is rejected without writes.
- The selection JSON adds the LifeState case-death selection to the registered selection inventory.

## Verified results

All raw output is under `F:\paralls-verification\thread-a\m3-3-life-state-case-death-followup-20261201-01\`.

| Check | Command or selection | Result |
|---|---|---|
| Focused regression | From `backend`, with `PYTHONPATH` set to the A worktree `backend`: `python -m pytest -q -p no:cacheprovider tests/test_life_state_case_death_caller.py` | `22 passed, 2 warnings`, exit 0 |
| New case-death selection | `selection-life-state-case-death` | `selected=1 problems=0 improvements=0` |
| Frozen Ownership | `frozen-ownership` | `selected=24 problems=0 improvements=0` |
| Frozen Modifier | `frozen-modifier` | `selected=12 problems=0 improvements=0` |
| Frozen Equipment | `frozen-equipment` | `selected=87 problems=0 improvements=0` |
| Frozen Inventory | `frozen-inventory` | `selected=56 problems=0 improvements=0` |
| Frozen shared replay | `frozen-shared-replay` | `selected=990 problems=0 improvements=0` |
| Registered selection inventory | 91 registered JSON selections | `selection_count=91 failed=0`, 503 selected nodes, all `problems=0 improvements=0` |
| Backend full suite | From `backend`, with `PYTHONPATH` set to the A worktree `backend`: `python -m pytest -q -p no:cacheprovider tests` | `10,919 passed, 5 failed, 2 skipped, 2 xfailed, 227 warnings`, exit 1 |

The five backend full-suite failures were rerun at the clean base revision in `F:\codex-temp\a-m3-3-case-death-baseline-20261201`. The same five tests failed there. Their names are recorded in `baseline-full-failures.log`, so the full-suite result remains failed and is not attributed to this patch.

A repository-root pytest attempt stopped during collection because `scripts/verification/tests/test_motion_profile_contract.py` imports unavailable `jsonschema`. No package was installed. The raw output and exit code are in `full-backend.log` and `full-backend-exit.txt`.

## Evidence level and remaining coverage

- **Verified:** focused LifeState case-death tests, dedicated selection, five frozen selections, all 91 registered selections, Python/SQLite/import environment, and reproduction of all five backend-suite failures at the clean base revision.
- **Static:** source review confirms the duplicate branch reconstructs the expected batch and delegates receipt validation to `replay_duplicate` before returning the previous event.
- **Not verified:** clean full-backend success, repository-root full pytest collection, production Gate values, deployment, live Unreal transport, and complete siege. M3-3 remains in progress.

## Reproduction notes

Set `PYTHONPATH` to the A worktree's `backend` directory before running pytest. The full backend output is `full-backend-tests.log`; its exit code is `full-backend-tests-exit.txt`. Selection outputs are in the corresponding `selection-*`, `frozen-*`, and `registered-selections` subdirectories.
