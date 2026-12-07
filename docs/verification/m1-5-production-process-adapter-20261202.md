# M1-5 Production Process adapter evidence

## Authority and provenance

User approved independent versioned contract and necessary family/descriptor wiring after the immutable @1 regression. Claim C-A-001 was committed and pushed as `2345bb04` before the repair. Original implementation base is `a89e015bb2958198aed4577b9829bf3005a90b95`. TDD and focused repair verification ran on the uncommitted worktree atop `2345bb04`. The first committed selection and full backend runs used `177209461c722751ebb51e3f01f005b74b6d0504`, with documentation updates outside the backend source set. M1-5 and Architecture v2 remain incomplete.

Design and its architecture, sequence and data-flow diagrams are in `../superpowers/specs/2026-12-02-production-process-adapter-design.md`. Plan is `../superpowers/plans/2026-12-02-production-process-adapter-implementation-plan.md`.

已验证 environment is Python 3.12.2, SQLite 3.43.1, and `app.__file__` under `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`. Each runner sets worktree PYTHONPATH and checks interpreter/import before pytest. TEMP, TMP and basetemp use F. Raw directories are

- Initial implementation and failed full run `F:/paralls-verification/thread-a/m1-5-production-process-adapter-20261202-01/`.
- Version-contract RED/GREEN and review fix `F:/paralls-verification/thread-a/m1-5-production-process-v2-20261202-01/`.
- First committed selection/full sweep `F:/paralls-verification/thread-a/m1-5-production-process-v2-20261203-01/`.

## Versioned executable contract

Immutable `recipe_production@1` family, contract and descriptor retain their original event allowance. The three existing Production test files retain their original contents. The closed-family expected list adds @2 and retains every per-row exact-event assertion. No frozen failed-node assertion changes. `claims/thread-a.md` records the additive contract scope before that expected-list change.

Process adoption uses `recipe_production@2`, `inf:construction-recipe-production@2`, `descriptor:construction-recipe-production@2`, `capability:recipe-production@2` and `outcome:recipe-production@2`. Recipe content, accepted intent schema, predicate/effect and source semantics reuse @1. Explicit package migration publishes a new revision with updated capability/outcome references and recomputed digests, then installs/activates it through GameplayPatchRegistry. The test `_process_manifest` is an executable vector for this procedure. No save is rewritten on activation. An unchanged @1 package continues to produce singleton run receipts.

@2 start commits `[run_started, process_started@1, process_step_done@1]`. Completion commits `[run_finished, process_step_done@1, process_completed@1]`. Failure commits `[run_failed@1, process_failed@1]`. All facts share one atomic Owner transaction and facility stream. Principal is `actor_gameplay.construction_production_domain`, visibility `project`, schema version 1. Process identity hashes facility/run. Definition reference begins `process_def:recipe_production@2:` and hashes the immutable recipe snapshot and provenance. Initial tracked writes require the @2 descriptor. Step references resolve to the actual committed transaction and original domain result event. Input revisions are actual read/expected stream heads, excluding legacy recipe-duration pins.

A persisted @2 run-start descriptor requires the complete lifecycle vector during duplicate replay and reconstruction. Missing sidecars, missing/forged receipt/results and singleton terminals reject. Before start, a tracked facility/run identity must be unused across historical versions. Reverting package activation also cannot reuse an existing Process run identity. Both directions reject with snapshot equality and unchanged reconstruction. A fresh @2 run after @1 completion remains supported. Pure @1 history remains readable without inferred Process state.

Complete Production schema composition is opt-in through `register_construction_production_event_schemas`. Seven lifecycle EventSchemas are registered/discoverable. This adapter authors started, step_done, completed and failed. Interruption/resumption/cancellation command authoring remains 未做.

## Changed paths

| Path | Change | Status |
|---|---|---|
| `backend/app/gameplay/production_process_runtime.py` | Atomic lifecycle vectors, provenance, receipt validation and full/checkpoint-tail reconstruction | 已验证 focused |
| `backend/app/gameplay/production_process_event_schema.py` | Seven lifecycle registrations | 已验证 schema/discovery |
| `backend/app/gameplay/construction_production_runtime.py` | Explicit @2 package routing, atomic start/finish/failure, exact replay and cross-version identity rejection | 已验证 focused |
| `backend/app/gameplay/event_schema_registry.py` | Production bundle composition | 已验证 opt-in assembly |
| `backend/app/gameplay/governed_contract_catalog.py` | Independent @2 descriptor/reader registration | 已验证 admission |
| `backend/app/gameplay/closed_generic_gameplay_families.py` | Add immutable @2 row | 已验证 exact matrix assertion |
| `backend/tests/test_closed_generic_family_contracts.py` | Append @2 expected family, retain assertions | 已验证 |
| `backend/tests/test_production_process_adapter.py` | Normal/reject/legacy/upgrade/downgrade/receipt/SQLite/checkpoint vectors | 已验证 |
| `docs/verification/selection/m1-5-production-process-adapter.json` | 28 nodes, including immutable matrix, negative admission and cross-version replay regressions | Final comparison below |

Documentation also updates design/plan, board, handoff, comms, daily and the preceding package-finish receipt delivery note. Exact staged paths/line counts and P-1 scan are retained in the final raw directory.

## Original combined-state verification

These results preceded the independent-version repair. They do not describe a committed adapter or the final repaired source.

- Focused final suite `123 passed, 2 warnings`, exit 0.
- Frozen five 24/12/87/56/990, totaling 1,169 occurrences. All 98 registered selections totaled 732 occurrences. All 103 comparisons had `problems=0 improvements=0`.
- Full backend `5 failed, 11052 passed, 2 skipped, 2 xfailed, 227 warnings in 1561.85s`, exit 1. Source hashes were unchanged during that run.
- Newly introduced failure was `test_closed_generic_family_contracts.py::test_closed_family_matrix_has_one_immutable_owner_contract_per_family`. Exact-parent a89e015b isolated F worktree returned `1 passed, 2 warnings in 0.48s`. The temporary worktree was removed. Original @1 allowance expansion was rejected and restored.
- Four other failures were missing `tokenizers`, Godot `CharacterMotor` resolution, Population cold-ready `resource_bounds.passed=false`, and Godot `CharacterEmbodimentAssetRegistry` resolution. They appeared in earlier evidence but were not rerun at exact parent during this unit. Machine-performance attribution remains limited.

## Version repair and final verification

Raw runner commands use the pinned interpreter. `run.py <label> <pytest arguments>` records expanded command, HEAD, import, SQLite and Python in `<label>-environment.json`, with complete stdout/stderr in `<label>.log`.

| Run | Actual result | Classification |
|---|---|---|
| version-contract-red | 2 failed | 已验证 missing @2 admission and implicit @1 migration |
| version-contract-green | 82 passed, 2 warnings | 已验证 initial @2 repair |
| version-provenance-red | 2 failed | Missing lifecycle accepted; second case initially hit capacity fixture |
| descriptor-boundary-red | 1 failed | 已验证 after fixture correction, direct legacy provenance wrongly accepted |
| version-provenance-green | exit 4, no tests ran | Wrong nonexistent test filenames, retained raw |
| version-provenance-green-02 | 124 passed, 2 warnings | 已验证 corrected command |
| version-reuse-red | 1 failed | 已验证 @1 to @2 reused run committed |
| version-downgrade-red | 1 failed | 已验证 @2 to @1 reused run committed |
| version-final-green | 153 passed, 2 warnings, 2.59s | 已验证 ten-file focused suite after review fix |

The first version-repair selection sweep began before the cross-version fix and selection expansion. Its manifest predates the final source freeze. Its results remain intermediate evidence. Final sweep uses the separate 20261203 directory.

Exact final focused command from A root

```powershell
& 'D:/Temp/paralls-g0-py312/Scripts/python.exe' F:/paralls-verification/thread-a/m1-5-production-process-v2-20261202-01/run.py version-final-green backend/tests/test_production_process_adapter.py backend/tests/test_closed_generic_family_contracts.py backend/tests/test_recipe_production_descriptor_binding.py backend/tests/test_recipe_production_construction.py backend/tests/test_recipe_production_finish_receipts.py backend/tests/test_process_runtime.py backend/tests/test_owner_commit_builder.py backend/tests/test_construction_production_run_receipts.py backend/tests/test_unified_bakery_failure_recovery.py backend/tests/test_fact_type_registry.py -q
```

### First committed verification

At `177209461c722751ebb51e3f01f005b74b6d0504`, the frozen five selected 1,169 occurrences and 98 registered selections selected 739. All 103 had `problems=0 improvements=0`. Full backend returned `8 failed, 11056 passed, 2 skipped, 2 xfailed, 228 warnings in 1432.66s`, exit 1. Runner confirmed unchanged source hashes. The original immutable @1 matrix failure cleared. Three new failures reproduced in the subsequent targeted run.

| Finding | Attribution |
|---|---|
| Closed generic family Harness and Harvest-to-custody gate | Both invoke the verifier for the fixed 12-family foundation matrix. The verifier counted the @2 admission as a thirteenth foundation row. |
| Construction/Government descriptor snapshot | It compared the pinned descriptor subset and unexpectedly included the added @2 descriptor. |
| Runtime Process transport backpressure | Full suite failed on pending child send-task cleanup. The node passed independently at the same code, so attribution remains unverified. |
| Calibration, two Godot headless probes and Population cold-ready | Same failing nodes as the previous full run. Exact-parent reruns remain outstanding. |

### Family verification repair

Claim C-A-002 at `af6b698c` records the authorized reader scope. Commit `491c113eb7b619d6b0bda38d94f87f927888c9fb` keeps the original foundation matrix and evidence thresholds, lists additional admitted contracts in `additional_contract_family_refs`, and pins the @2 target event vector in the Production tests. The existing snapshot still checks its original descriptor subset. Harvest source, verifier assertions about its evidence, and its test code are preserved.

Raw logs are under `F:/paralls-verification/thread-a/m1-5-production-process-v2-readers-20261203-01/`. `reader-red` returned `3 failed, 1 passed, 2 warnings`, exit 1. `reader-green` returned `76 passed, 2 warnings in 45.12s`, exit 0. Expanded commands are in the paired environment JSON. The 28-node selection adds all three regression nodes. The repaired code passed the frozen five comparisons (1,169 selected occurrences) and all 98 registered selections (742 occurrences). All 103 comparisons returned `problems=0 improvements=0`. The Production selection returned `selected=28 problems=0 improvements=0`. Raw comparison commands and results are in `selection-results.json`. Full backend results are recorded below. The new runner also sets TMPDIR to F. The preceding committed full log shows that an inherited TMPDIR still placed some transient Harness directories under D despite TEMP/TMP being on F.

### Full backend and path diagnosis

Full backend at `445b7d601699603a084d8cd43788e00930114e70` exited 1 with `19 failed, 11045 passed, 2 skipped, 2 xfailed, 227 warnings in 1493.72s`. The three family/descriptor failures cleared. Of the 19 nodes, 18 also failed at parent `a89e015bb2958198aed4577b9829bf3005a90b95` in a 19-node run with LFS smudge skipped. Transport backpressure passed in the parent rerun and remains unattributed. Four other parent failures cover missing tokenizers, two Godot probes and Population cold-ready. The remaining 14 nested Harness nodes failed under the long F temporary root. The reported paths were 261–279 characters. All 14 passed on `fe8d4b72e0f18af55230ba6a25af1492e7e6bef2` with TEMP, TMP and TMPDIR set to `F:/a-tmp-p2-01`. The short-path run returned `14 passed, 26 deselected, 2 warnings in 11.66s`. Raw full and parent logs are in the reader verification directory above. Short-path evidence is in `F:/paralls-verification/thread-a/m1-5-production-process-short-temp-20261203-01/`. The short-path full rerun is complete and recorded in `docs/verification/m1-5-temporal-process-20261203.md`; it returned four failures identical to the immediately prior short-path full run.

## Consumer evidence and review

仅静态 initial `consumers-rg.txt` retains line-numbered matches, while `consumers-ast.json` enumerates 42 syntactic package calls and one application call. The application failure call in `bakery_reference_runtime.py` follows a low-level legacy start. Bakery mirrors, semantic fragments, evidence/certification readers and domain projection are enumerated. Dynamic invocation completeness and remote consumers remain 未核实. Version-repair reader matches are retained separately in the final raw directory.

已验证 P-3 assertions place all seven lifecycle event types in `FACT_TYPE_REGISTRY.event_types()` with domain `construction_production`, and schema-enforced package start/finish execute. Live graph transport remains 未覆盖.

Independent review found completed Process identity reuse in the first implementation and cross-version identity reuse in the @2 repair. Each was reproduced RED before correction. Final upgrade/downgrade tests assert zero writes and readable history. No deferred Minor findings. Review did not cover the full backend, all selections, Harness, live transport, SQLite fault injection or concurrency.

Engineering decisions retained from the execution ledger

- Production schema assembly stays opt-in. Deployments must register the complete Production bundle.
- Initial @1 allowance expansion was disproved by full regression and replaced by the user-approved @2 contract. Adoption requires explicit package revision activation.
- Receipt and checkpoint source validation scan full history using existing EventStore APIs. Scaling cost remains 未核实.
- Failed Process compensation evidence is empty because no committed compensation command executed. Future orchestration must commit its own compensation evidence.

## Unit DoD

| Item | Bounded adapter status |
|---|---|
| U1 | 仅静态 existing Production Owner reused |
| U2 | 已验证 lifecycle FactType discovery; complete subject-facing migration 未做 |
| U3 | 已验证 seven EventSchemas and domain registration |
| U4 | 已验证 shared batch/replay/Process reducer reuse; provenance retained |
| U5 | 已验证 covered normal/reject/retry/durable reconstruction; complete domain R1–R3 未核实 |
| U6 | 已验证 focused; consumer completeness 仅静态 |
| U7 | 已验证 project visibility/source; subject read_as migration 未做 |
| U8 | 已验证 independent @2 package admission; complete ProcessDef package/Resolver migration 未做 |
| U9 | First committed full exited 1. Repaired selections returned zero differences. Repaired full exited 1. Short-path full rerun had 4 failures identical to the prior short-path run. Harness all 未运行. |
| U10 | Evidence and scope recorded; reader repair SHA 491c113e |
| U11 | 28-node negative/replay and verifier regression selection registered |

## Rollback and uncovered work

A source revert can remove this adapter while retaining shared Process prerequisites. Saves with new lifecycle facts and multi-event receipts need a reader-compatible binary or explicit data migration. Historical-data rollback is 未核实.

At least two more concrete Process families, temporal scheduler/tick/exit/catch-up, Pool settlement and interruption/resumption/cancellation commands remain 未做. Subject-facing read_as, production dispatch completeness, scaling, arbitrary storage corruption, live Godot/Unreal transport, production Gate values, deployment and full siege remain 未覆盖. Harness all is 未运行. The repository requires an explicitly supplied Godot executable on the external runtime machine for all/mainline, and this run has no GODOT_EXE input.
