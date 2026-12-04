+# M1-5 Production Process terminal-owner receipts

## Baseline and scope

- Git baseline: `e5fecd0a7930a5bce1439f89852fa248e090acc2`, branch `thread-a/ownership-bond-followup-20261121`.
- Verification covered the A worktree with the terminal-owner code and tests described here. Changes were uncommitted at verification time.
- Python 3.12.2: `D:\Temp\paralls-g0-py312\Scripts\python.exe`.
- SQLite 3.43.1.
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Pytest temporary directories and output logs for these runs were directed to F:.

## Verified worktree evidence

- `py_compile` passed for `semantic_authority.py`, `construction_production_runtime.py`, and `production_process_runtime.py`.
- Final focused regression command covered the new terminal receipt tests, Production Process adapter, recipe finish receipts, Construction finish, Semantic finish, Frost package admission, canonical hazard propagation, and regional Ecology. Result: `121 passed, 2 warnings`, exit 0. Raw output: `F:/pv/ta/m1p5-final-focused-20261204-01/pytest.log`.
- The terminal-owner selection returned `selected=7 problems=0 improvements=0`. All 130 registered selections executed 817 test nodes with `problems=0 improvements=0`. Raw output and per-selection logs: `F:/paralls-verification/thread-a/m1-5-final-registered-20261204-01/`.
- Frozen Architecture v2 selections were run serially with the 3bf3418e comparison runner:

| Selection | selected | problems | improvements |
|---|---:|---:|---:|
| ownership | 24 | 0 | 0 |
| modifier | 12 | 0 | 0 |
| equipment | 87 | 0 | 0 |
| inventory | 56 | 0 | 0 |
| shared-replay | 990 | 0 | 0 |

  Raw output: `F:/paralls-verification/thread-a/m1-5-final-frozen-20261204-01/`.
- Full backend command: `python -m pytest -p no:cacheprovider --basetemp F:/pv/ta/m1p5-terminal-owner-full-20261204-02/pytest-temp -q backend/tests`. Result: `5 failed, 11127 passed, 2 skipped, 2 xfailed, 227 warnings`, exit 1, elapsed 1515.00 seconds. Raw output: `F:/pv/ta/m1p5-terminal-owner-full-20261204-02/pytest.log`.
- The full run preceded a mechanical helper-signature cleanup in `production_process_receipt_vector` and its call sites. The exact final worktree received the focused, all-registered, and frozen-selection reruns above, but the full backend suite was not rerun after that cleanup.
- The five failed nodes were `test_all_22_repaired_budgets_equal_fixed_official_usage`, `test_task45_headless_probe_observes_shared_path_and_contact_contract`, `test_cold_ready`, `test_recovery_owner_probe_measures_original_startup_before_full_oracle`, and `test_task8_headless_registry_probe_resolves_profiles_and_blocks_rejected_registration`. The same five names appear in the earlier full-run record H-A-458 at code snapshot `35588b4d`. The current full run does not establish a full-suite pass.
- `git diff --check` passed.

## Behavior covered by this slice

- Finishes through both Frost routes and both Semantic routes for active Production @2 runs atomically append `run_finished`, `process_step_done`, and `process_completed` under the Production principal.
- Semantic payload digest, pinned/read revisions, and result-linked outbox are retained. Exact retries return the original receipt without writes. Production @1 receipt paths remain single-event.
- Explicit legacy reconciliation appends only the missing Process terminal events, preserves the historical result, and validates full replay and checkpoint-plus-tail replay equivalence.
- Unknown and wrong-type reconciliation inputs reject without writes.

## Unit evidence depth

- U5/U6: verified only for the named Production @2 Frost/Semantic terminal paths and historical reconciliation behavior above.
- U8: full replay and checkpoint-plus-tail equivalence verified for the reconciled Process projection.
- U9: focused and full backend test runs recorded above. The full run exited 1.
- U10/U11: evidence and the dedicated selection are registered as described above.
- Other M1-5 acceptance criteria are not established by this slice.

## Incomplete or unverified

- M1-5 remains in progress. This slice does not complete broader scheduler, temporal Pool settlement, Status cadence/exit, or domain migration acceptance.
- Harness `all`, production Gate values, deployment, live Unreal transport, and complete siege flow were not run.
- No full-suite pass, M1-5 completion, or merge readiness is claimed.
