# Pool checkpoint bounded cost evidence

## Source and execution

Measured source `7e24e9afb24bce870634466b3b2bde3cca948d15`. Tracked runtime unchanged throughout the run. Documentation plan/board edits and inherited untracked paths were present. The [measurement plan](m1-3-pool-checkpoint-measurement-plan-a-20261207.md) defines scope. Architecture, sequence and data-flow diagrams are linked through [the checkpoint implementation plan](m1-3-pool-checkpoint-plan-a-20261207.md).

Python3.12.2, SQLite3.43.1 and app import from this A worktree were asserted by the executable. TEMP/TMP/TMPDIR used F:/t/a-pm1207. Raw root `F:/paralls-verification/thread-a/m13-pool-checkpoint-measurement-7e24-20261207-01/` retains measure.py, measurement.log, results.json, SQLite histories and two cProfile dumps/text summaries. The source HEAD was asserted before and after execution.

Reproduce from the A root after setting PYTHONPATH to its backend and all temporary variables to an existing F directory.

```powershell
& 'F:/codex-temp/paralls-g0-py312/Scripts/python.exe' 'F:/paralls-verification/thread-a/m13-pool-checkpoint-measurement-7e24-20261207-01/measure.py' '<new-empty-F-output-directory>'
```

The script pins source7e24e9af. Reproduction at another source requires an explicit source adjustment recorded with the new run.

## Method and verified outcomes

Four independent histories were generated through normal initialize/adjust writers, for memory/SQLite and256/1024 events. Each command committed. Bounds were0..100, initial50 and alternating +1/-1 adjustments, final51. Each checkpoint covers75% of source events. SQLite was closed/reopened before baseline reading and again after checkpoint persistence. Each path has three warmups and25 timed reads. Direct paths use the already materialized event list. Store paths include read_stream and checkpoint lookup. Timings exclude the equality assertion after each measured call. p95 is nearest-rank over25 samples.

Raw completion `MEASUREMENT_COMPLETE cases=4 timed_reads=400 warmup_reads=48 profile_reads=20`, exit0. Every projection exactly equals continuous reconstruction. Full exported store snapshots agree before/after read-only stages, including profiling and corrupt-checkpoint rejection. Checkpoint persistence is an explicit setup write between baseline and checkpoint store measurements. Corrupted state is rejected in every case with pool_checkpoint_source_conflict. SQLite reopen preserves the persisted snapshot exactly.

| Store | Events | API path | Median ms | p95 ms |
|---|---|---|---|---|
| memory | 256 | direct_full | 0.7464 | 0.7591 |
| memory | 256 | store_full | 1.4123 | 1.4613 |
| memory | 256 | direct_checkpoint | 0.7800 | 0.8206 |
| memory | 256 | store_checkpoint | 1.5150 | 1.6005 |
| memory | 1024 | direct_full | 4.3840 | 4.6191 |
| memory | 1024 | store_full | 9.2613 | 9.9286 |
| memory | 1024 | direct_checkpoint | 4.6055 | 4.8182 |
| memory | 1024 | store_checkpoint | 10.4136 | 11.0573 |
| sqlite | 256 | direct_full | 1.2449 | 1.4338 |
| sqlite | 256 | store_full | 2.7717 | 3.0053 |
| sqlite | 256 | direct_checkpoint | 1.2772 | 1.4493 |
| sqlite | 256 | store_checkpoint | 2.9274 | 3.1177 |
| sqlite | 1024 | direct_full | 5.0132 | 5.2419 |
| sqlite | 1024 | store_full | 15.7995 | 16.6142 |
| sqlite | 1024 | direct_checkpoint | 5.1468 | 5.3990 |
| sqlite | 1024 | store_checkpoint | 16.3356 | 17.9827 |

Individual samples, normal-writer generation duration and checkpoint creation duration are in results.json. These are single-run warm API measurements in one fixed order, with no interleaving or randomized order. Background load and order effects are uncontrolled. The bounded measured medians are higher with checkpoints in all four store cases. No production latency budget has been established by this run.

## Static interpretation and profile evidence

At the measured source, pool_runtime.py191 rebuild_from_store loads the whole source stream and208 rebuild regenerates the canonical prefix checkpoint before restoring state and applying tail. This preserves the existing source-conflict validation contract. The1024-event SQLite profile records10 calls to read_stream,20 calls to _rebuild, and10 create_checkpoint calls. Cumulative times are0.170s for read_stream,0.113s for _rebuild and0.089s for create_checkpoint within0.289s of profiled adapter execution. Nested times overlap and profiling overhead applies.

The source dependency explains why a bounded tail alone does not establish bounded source-read cost. A future optimization must preserve rejection of conflicting source/checkpoint pairs and receive its own implementation and acceptance evidence. Runtime optimization and automatic checkpoint scheduling were not implemented in this unit.

## Verification depth and DoD

| Criterion | State in this unit |
|---|---|
| U1 Owner | Only static, existing classification retained |
| U2 FactType | Only static, existing declarations retained |
| U3 schema/P-3 | No event/schema changes, new P-3 execution unperformed |
| U4 shared primitive | Bounded measured through existing Pool APIs |
| U5 replay/zero writes | Exact equality, corrupt rejection and snapshot zero writes verified for four histories |
| U6 consumers | Pool adapter and SQLite reopen measured, full Morale/transport measurement unperformed |
| U7 visibility | Unperformed, existing partial functional evidence remains separate |
| U8 content/Resolver | Unperformed, no content implementation in this unit |
| U9 regression | Measurement exit0, docs tests recorded below, full backend/Harness/selection reruns unperformed for docs-only evidence |
| U10 paths/revert | Five documentation paths only, actual revert/transplant unperformed |
| U11 selection | Existing17-node checkpoint manifest retained, no new runtime-test selection |

Prior full/Harness failures retain their source-specific records. Production D6 acceptance,4096-event behavior, automatic checkpoint production, complete U7/U9, deployment/live Unreal/full siege remain open. No new input is requested from B for this measurement. B publication and integration remain owned by their responsible maintainers.

## Documentation checks and publication

Documentation check `scripts/verification/tests/test_docs_checks.py` returned `4 passed in 0.18s`. Import probe verified Python3.12.2/current A app/SQLite3.43.1. Added-lines P-1 scan and cached diff checks are recorded in external precommit.json. Source identity and raw output are recorded above. External delivery.json records the eventual documentation SHA, A-branch remote equality and protected refs after publication. F:/t/a-pm1207 remains as the owned run temp directory. No cleanup attempted. Prior retained paths remain recorded in their original evidence.
