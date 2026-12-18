# M3-3 Contract R2 selective intake into A worktree

## Source and composition

- A worktree branch: `thread-a/ownership-bond-followup-20261121`.
- Source A HEAD: `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`, parent `f4857d21dd7d84080d820ce288735392ef6e1f2e`. The checkout is 8 commits behind its configured A upstream. Its worktree already contained other user changes before this intake.
- B source code commit `5e1b4fda39395da5695dd30a489af039f5ef9743`, parent `49dbf8013b90d565822c2abb4f84195809b69d19`, adds fulfillment receipt validation and four regressions.
- B source code commit `a75924c260df9e2f7624885d0f56d048be4a0e38`, parent `a65dc41b24b679199179cfa19d71910825262c5d`, binds admission replay to the requested idempotency key and adds a cross-key regression. The intermediate documentation commit `a65dc41b24b679199179cfa19d71910825262c5d` has parent `5e1b4fda39395da5695dd30a489af039f5ef9743`.
- Both code commits are ancestors of B remote ref `origin/thread-b/contract-r2-20261129`, currently `cd5e70e0265f64dc1531d95582ca00b30b5efd11`. They are not ancestors of A HEAD or `origin/integration`, currently `cd79102589670d64ac8d8b342dd91673c4d710e3`.
- A selectively applied the code/test diff from B base `49dbf801` through `a75924c2` to five paths only: `contract_runtime.py` and four Contract tests. The composed tree is an uncommitted A working tree, not a new commit or clean-checkout SHA. No B worktree/ref or integration/main ref was changed.
- The R2 tests are not among the frozen 22 baseline-failure nodes, so no P-2 baseline-node claim was needed. The intake changes no event type, schema, stream, persisted payload or write vector.

## Verification

| Run | Source and command scope | Result | Interpretation |
|---|---|---|---|
| RED | B parent `49dbf801` with the four test files from the R2 diff; Python 3.12.2, SQLite 3.43.1 | `5 failed, 15 passed, 2 warnings`, exit 1 | The five new receipt-integrity cases reproduced against the old implementation. |
| GREEN | A worktree HEAD `794a83a0` plus all pre-existing dirty A changes and the selective R2 patch; four changed test files | `20 passed, 2 warnings`, exit 0 | The R2 behavior passes in the current A worktree composition. This is not an isolated commit verification. |
| R2 selection | Same A worktree composition; `m3-3-contract-r2-a-working-tree-20261210.json` | `selected=6 problems=0 improvements=0`, exit 0 | The six registered R2 admission/fulfillment regression nodes match the frozen comparison profile. |

- Python resolved `app.__file__` to `F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend\\app\\__init__.py`. SQLite was `3.43.1`.
- Exact command for the GREEN run: `F:\\codex-temp\\paralls-g0-py312\\Scripts\\python.exe -m pytest -q --basetemp F:\\paralls-verification\\thread-a\\contract-r2-selective-a-integration-20261210-01\\pytest-temp-green <four test files>` with `PYTHONPATH=F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend`.
- Selection command: `python docs/verification/absorb-main-3bf3418e/compare_selection.py --repo <A worktree> --selection docs/verification/selection/m3-3-contract-r2-a-working-tree-20261210.json --output F:/paralls-verification/thread-a/contract-r2-selective-a-integration-20261210-01/r2-selection`.
- Raw environment, RED, GREEN and selection output: `F:/paralls-verification/thread-a/contract-r2-selective-a-integration-20261210-01/` (`red-environment.log`, `red-49db.log`, `green-environment.log`, `green-focused.log`, `selection.log`, and exit-code files).
- `git diff --check` and `git diff --cached --check` passed on the A worktree. The A branch tip itself was not committed or pushed.

Further verification on the same A working-tree composition covered the six Contract files listed in B's evidence at cd5e70e0. Result: 37 passed, 2 warnings, exit 0. Raw log: F:/paralls-verification/thread-a/a-unified-r2-contract-20261210-02/focused.log.

The frozen comparisons selected Ownership 24, Modifier 12, Equipment 87, Inventory 56 and shared-replay 990 nodes. All five ended with problems=0 improvements=0 and exit 0. Raw summary: F:/paralls-verification/thread-a/a-unified-r2-frozen-20261210-01/summary.log.

## Still open

- Public-milling fulfillment hardening at B commit af68af74 is already in the B parent tree 49dbf801 and is outside this intake patch. The public-milling test file ran using A's current definitions. The 37 A passes and B's recorded 39 passes describe different source compositions. Public-milling patch equivalence and standalone intake remain to be checked.

- Full backend, Harness all, integration composition and clean-checkout validation were not run for this mixed A worktree state.
- M3-3 remains in progress. This intake closes only the listed Contract R2 replay paths and does not complete a migration unit or Architecture v2.
- Machine generic persistence/replay/checkpoint and revision-triggered reevaluation remain open as recorded in `six-primitives-current-a-20261210.md`; the formal Machine writer still needs a declared Owner stream and authoritative input contract.
