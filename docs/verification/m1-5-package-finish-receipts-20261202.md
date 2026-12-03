# M1-5 package finish receipt validation

## Scope and provenance

The user authorized continued Thread A implementation. A repaired the package completion retry entry before adding Process lifecycle batches. This engineering decision prevents `settle_recipe_production_finish` from bypassing the low-level receipt validator. The diagrams and original receipt contract are in `m1-5-production-run-receipts-20261202.md`. Actual Production Process migration is planned separately in `../superpowers/specs/2026-12-02-production-process-adapter-design.md`.

**已验证** inputs are the uncommitted A working tree on `521f452642a67a61988178b0f62288d38cf93d67`. Raw output is `F:/paralls-verification/thread-a/m1-5-package-finish-receipts-20261202-01/`. Python is exactly 3.12.2, SQLite 3.43.1, and `app.__file__` is `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`. TEMP/TMP and pytest basetemp are on F. Imports were checked before pytest/comparator execution. Selection hashes and exact comparison commands are retained in `selection-manifest.json` and `selection-results.json`.

## Commands and results

From the A worktree root, set `PYTHONPATH` to its `backend`, `TEMP` and `TMP` to the raw directory, `PYTHONDONTWRITEBYTECODE=1` and `PYTEST_ADDOPTS=-p no:cacheprovider`. Before each pytest, verify Python 3.12.2 and that `app.__file__` resolves under this worktree. The focused command is below, with a fresh basetemp on F.

```powershell
& 'D:/Temp/paralls-g0-py312/Scripts/python.exe' -m pytest -q backend/tests/test_recipe_production_finish_receipts.py backend/tests/test_construction_production_run_receipts.py backend/tests/test_recipe_production_construction.py backend/tests/test_recipe_production_descriptor_binding.py backend/tests/test_recipe_production_content_schema.py backend/tests/test_process_runtime.py --basetemp F:/paralls-verification/thread-a/m1-5-package-finish-receipts-20261202-01/green2-temp
```

| Execution | Actual result | Classification |
|---|---|---|
| RED before repair | 6 failed, 1 passed, 2 warnings | 已验证，normal package retry accepted invalid receipts |
| First focused run | 1 failed, 106 passed | 已验证，test fixture used dataclasses.replace on a Pydantic transaction |
| Corrected fixture and final focused run | 107 passed, 2 warnings, exit 0, 1.56s | 已验证，transaction fixture now uses model_copy |
| Frozen Ownership/Modifier/Equipment/Inventory/shared-replay | 24/12/87/56/990, each problems=0 improvements=0 | 已验证，1,169 selected occurrences |
| All 97 registered unit selections | 714 selected occurrences, each problems=0 improvements=0 | 已验证，102 total comparisons including frozen five |
| Full backend and Harness all | 未运行 | 未覆盖本片 |

The new seven-node selection is `selection/m1-5-package-finish-receipts.json`. Comparator invocation is `python docs/verification/absorb-main-3bf3418e/compare_selection.py --repo <A> --selection <selection.json> --output <new-directory>` with exact arguments retained in the raw JSON. Overlapping node occurrences are counted separately. Prior full-backend results retain their own commit provenance.

## Compatibility and static evidence

The runtime now reuses `_validated_run_replay` at the normal package finish duplicate branch. The event type, event count, run/tick comparisons and persistence shape retain the existing contract. Six negative regressions cover five receipt mutations and a coherently substituted transaction/event type. Snapshot equality verifies rejection writes nothing. A valid exact retry returns the original receipt and a changed tick retains `recipe_production_finish_idempotency_reused`.

**仅静态** `callers-rg.txt` contains line-numbered entry/error-code matches. `callers-ast.json` records nine syntactic package-finish calls and zero application calls. This establishes test/delegation evidence only. Dynamic callers and production dispatch remain 未核实. `process-consumers-rg.txt` supports the next adapter design audit.

One independent scoped review found no Critical, Important or Minor findings. The reviewer did not run tests. Its accepted disposition is retained in `final-review.txt`. Full request equality, durable reopen at this package entry and arbitrary database corruption remain 未覆盖. Earlier low-level reopen coverage is separate.

## Unit status and rollback

| Unit item | Status in this bounded prerequisite |
|---|---|
| U1 | 仅静态，existing Production authority reused |
| U2 | 仅静态，existing domain facts retained |
| U3 | 仅静态，existing EventSchema retained，Process schema 未做 |
| U4 | 已验证，normal package entry uses shared receipt validation |
| U5 | 已验证，receipt rejection and valid retry，complete G3 未核实 |
| U6 | 已验证，107 focused tests，caller completeness 仅静态 |
| U7 | 主体 reader migration 未做 |
| U8 | Process package migration 未做 |
| U9 | 已验证，frozen five and all 97 selections，production probe 未做 |
| U10 | 已验证，raw evidence and limitations recorded，merge gates pending |
| U11 | 已验证，seven-node regression selection executed |

Revert the bounded repair commit to restore prior behavior, while later Process adaptations remain independent. The code introduces no data conversion. Production lifecycle schemas/adapters, scheduler, Pool settlement and at least three family migrations remain 未做. Live transport, production Gate values, deployment and complete siege remain 未覆盖. M1-5 remains in progress.

## Committed delivery follow-up

Code commit `a89e015bb2958198aed4577b9829bf3005a90b95` was pushed to A. A distinct committed-code focused rerun returned `107 passed, 2 warnings`, exit 0, in `committed-focused.log` under the raw directory above. Earlier frozen/all-unit results retain their working-tree provenance. Later Production lifecycle adaptation has its own evidence and changes the receipt vector contract.
