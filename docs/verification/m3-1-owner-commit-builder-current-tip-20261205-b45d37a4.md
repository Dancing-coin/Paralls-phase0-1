# M3-1 OwnerCommitBuilder current A-tip revalidation

## Scope

This record revalidates the existing OwnerCommitBuilder slice at the A branch tip. It does not close M3-1 or claim Architecture v2 acceptance.

- Tested A commit: `b45d37a4730df36c5bc31dee87bdd383e42fdc4f`
- Previous comparison checkpoint: `a6aaee54aa540334673af4cedb66069364da07ea`
- Python: `3.12.2` at `F:\codex-temp\thread-a-python312\Scripts\python.exe`
- SQLite: `3.43.1`
- `PYTHONPATH`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- Worktree remained at the tested commit during registered selection execution.

## Verification

The focused OwnerCommitBuilder, Ownership, Credential, Holdings and Pool suite returned `67 passed, 2 warnings`.

Raw output: `F:\paralls-verification\thread-a\m31-current-b45d37a4-20261205-01\focused.log`.

The five frozen selections returned the following `selected/problems/improvements` values.

| Selection | Result |
|---|---:|
| ownership | `24/0/0` |
| modifier | `12/0/0` |
| equipment | `87/0/0` |
| inventory | `56/0/0` |
| shared-replay | `990/0/0` |

Raw outputs are under `F:\paralls-verification\thread-a\m31-current-b45d37a4-20261205-01\`.

All 132 registered selection manifests were run, covering 852 node executions. 851 nodes passed and one failed. The only difference was `tests/test_construction_production_run_receipts.py::test_run_exact_retry_survives_durable_reopen[start]` in `m1-5-production-run-receipts`, which changed from passed at the frozen baseline to failed at the current A tip. This node also failed when isolated at the current tip.

The same durable-reopen node passed on checkpoint `a6aaee54aa540334673af4cedb66069364da07ea`. `backend/app/gameplay/owner_runtime_base.py` and `backend/tests/test_owner_commit_builder.py` are unchanged between that checkpoint and the tested tip. The failure is therefore not attributed to the OwnerCommitBuilder slice. Its exact causal change has not been isolated. Construction ownership remains unassigned in the coordination record, so the failure is recorded for follow-up without changing that runtime.

Selection evidence is under `F:\paralls-verification\thread-a\m31-current-b45d37a4-20261205-02\`. The current-tip isolated output is `registered\m1-5-production-run-receipts.log`; prior-checkpoint and current-tip isolated outputs are `production-reopen-parent.log` and `production-reopen-isolated.log`.

The first selection-runner invocation failed because inherited `GIT_CONFIG_*` variables included `GIT_CONFIG_COUNT` without the corresponding `GIT_CONFIG_VALUE_0`. The successful registered-selection run cleared those inherited variables. The failed invocation is excluded from the counts above.

## M3-1 gate status

M3-1 remains `待门禁`. Focused coverage and all five frozen selections pass. The registered-selection gate has one unresolved regression outside the OwnerCommitBuilder files. The failure must be assigned and resolved before claiming that all registered selections pass.

This was a current-tip revalidation, not a fresh U1–U10 implementation review. U1–U10 acceptance is not reassessed by this record. Full backend, Harness `all`, deployment, live Unreal transport and complete siege were not run. No integration or main branch was modified.
