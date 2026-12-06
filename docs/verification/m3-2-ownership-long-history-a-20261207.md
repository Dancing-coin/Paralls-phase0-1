# M3-2 Ownership long-history measurement

## Scope and plan

Source is `b166255b52419802e8a6c40824672b692bcff040`, containing runtime `bc13e207e5dfabca61885d3fd67151d04a914b17`. This measurement-only unit extends the existing normal-writer workload to 256, 1024 and 4096 events. Implementation ownership, sequence and data flow are in [the companion implementation evidence](m3-2-ownership-snapshot-a-20261207.md#architecture-diagram).

- [x] Generate histories through normal grant_initial_title commands in memory and SQLite. Reopen SQLite at every measurement size.
- [x] Measure existing positive package fragment and wrong-holder rejection after three warmups, with 25 raw samples per API and mode. Retain exact output, zero-write snapshot and HEAD equality assertions.
- [x] Preserve the runner, command, app import, Python/SQLite versions, samples and profiles under a unique F-drive evidence root. Use a short existing F TEMP/TMP/TMPDIR.
- [x] Record results and U1–U11 limits, update board/handoff/daily and publish A.

This workload measures stable-head helpers. D6 production session budgets require their own registered session workload. A before/after 4096-event comparison is not part of this unit. Full backend and Harness results remain those recorded at the exact runtime commit in the companion evidence.

## Status

Measurement completed with exit 0 in 331.01 seconds. Runtime and test assertions are unchanged by this unit. No additional B factual input is required. Publication checks are recorded with the resulting documentation commit.

## Environment and reproducibility

Measured source is `b166255b52419802e8a6c40824672b692bcff040`, containing runtime `bc13e207e5dfabca61885d3fd67151d04a914b17`. Python 3.12.2, SQLite 3.43.1, Windows 11 and app import `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py` were asserted. TEMP/TMP/TMPDIR used the existing `F:/t/m32long1207-01`.

Raw evidence is under `F:/paralls-verification/thread-a/m32-ownership-long-history-b166-20261207-01/`. It contains `run.py`, `measure.py`, `command.json`, `import.log`, `measure.log`, `summary.json` and `results/`. Results retain all 300 raw timing samples, four cProfile dumps, a profile summary, environment metadata and the normally generated SQLite history. The SQLite store was closed after measurement. No temporary worktree or server was created.

The command from the A worktree root was `F:/codex-temp/paralls-g0-py312/Scripts/python.exe F:/paralls-verification/thread-a/m32-ownership-long-history-b166-20261207-01/run.py`. The launcher set the documented environment. The runner checked it and launched `measure.py --output <evidence-root>/results`. A rerun requires a fresh nonexisting output directory and corresponding updated runner paths. History generation uses normal `grant_initial_title` writes. History generation time is outside the timed API samples.

HEAD remained at the stated source. The tracked backend/packs/selection identity before and after was `f0d50e98812ae489f7552a2d80ffdcdc5d5bda3020eaf63bf00da51a60f8f932`. This equals the preceding runtime acceptance identity. Existing unrelated untracked paths were present.

## Measured helper results

Each row has three warmups and 25 samples. p95 is the nearest-rank 24th sorted sample. The workload returns a package exchange fragment for the current holder or rejects a wrong-holder transfer with `ownership_right_holder_mismatch`. Positive outputs equal the initial expected fragment, and the complete persistent snapshot is equal before and after each pair of reads. SQLite closes and reopens at each history size.

| Store | Events | API | Median ms | p95 ms |
|---|---:|---|---:|---:|
| memory | 256 | fragment | 1.4142 | 1.4352 |
| memory | 256 | rejected | 1.4090 | 1.4483 |
| memory | 1024 | fragment | 7.5234 | 8.2616 |
| memory | 1024 | rejected | 7.4556 | 15.0577 |
| memory | 4096 | fragment | 34.3775 | 102.4891 |
| memory | 4096 | rejected | 33.3877 | 101.0551 |
| sqlite | 256 | fragment | 1.9083 | 2.0970 |
| sqlite | 256 | rejected | 1.8977 | 2.0359 |
| sqlite | 1024 | fragment | 8.0922 | 15.5994 |
| sqlite | 1024 | rejected | 7.6648 | 8.5512 |
| sqlite | 4096 | fragment | 33.6834 | 70.0249 |
| sqlite | 4096 | rejected | 33.7985 | 70.9228 |

This single-run workload shows increasing helper cost as history grows. The 4096-event memory fragment p95 is 102.4891 ms and SQLite fragment p95 is 70.0249 ms. Rejection p95 is 101.0551 and 70.9228 ms respectively. The samples include local scheduling and garbage-collection variability. Causal attribution of individual tail spikes was not measured. A before/after 4096-event comparison was not run. D6 production session budgets remain unverified.

## Profile attribution and implementation boundary

At 4096 events, each of the four profiles instruments ten API calls. Cumulative seconds include nested calls and cannot be added across columns. These are instrumented totals, distinct from the sample p95 values above.

| Store and API | Total seconds | Projector rebuild cumulative seconds | Digest cumulative seconds |
|---|---:|---:|---:|
| memory fragment | 1.022693 | 1.015765 | 0.587640 |
| memory rejection | 1.082236 | 1.075664 | 0.642547 |
| SQLite fragment | 0.920630 | 0.912441 | 0.488424 |
| SQLite rejection | 0.957157 | 0.949028 | 0.508455 |

The current implementation reuses the event tuple at a stable head and rebuilds the Ownership projector on every operation. This workload attributes most instrumented cost to that rebuild, including canonical JSON digest computation. A projection-result cache, incremental projector or digest contract change was not implemented in this measurement unit. Their correctness and benefit would need separate scoped verification. Existing architecture, sequence and data-flow diagrams are linked in the scope section.

## Acceptance separation and remaining work

This measurement-only unit did not run pytest, registered/frozen selections, full backend or Harness all again. Exact-runtime acceptance belongs to `bc13e207e5dfabca61885d3fd67151d04a914b17` and is recorded in [the companion evidence](m3-2-ownership-snapshot-a-20261207.md#exact-commit-acceptance). That run recorded 38 focused passed, 136 registered manifests / 919 selected-node executions and frozen five `24/12/87/56/990`, all selected comparisons with problems 0 and improvements 0.

The companion full backend result remains `19 failed, 11201 passed, 2 skipped, 2 xfailed`, exit 1. Controlled targeted runs attribute 14 nested failures to the runner's long temporary path and reproduce the remaining five in the direct parent. Harness all exited 1 at docs, later profiles were unexecuted, and cleanup passed. This measurement does not change those gate results. H-A-552 and H-A-558 remain recorded escalations.

| Criterion | Status and scope |
|---|---|
| U1 boundary | 仅静态，existing Ownership authority and stable-head tuple reuse |
| U2 normal submit | 已验证，normal grant commands generate all measured histories |
| U3 schema and visibility | 仅静态，no persisted event or registry change |
| U4 replay and idempotency | 部分已验证，repeated exact outputs and reopened SQLite, duplicate submit tests not rerun |
| U5 zero writes | 已验证有限范围，persistent snapshot equality for measured positive and rejected calls |
| U6 recovery | 部分已验证，SQLite closes/reopens at each size, checkpoint-tail not run in this unit |
| U7 consumers | 部分已验证，two helpers, production session and complete consumer matrix remain open |
| U8 migration | 未做，本单元无内容或存档迁移 |
| U9 regression | 测量已验证，pytest/full/Harness未重跑，前一运行时门禁仍阻塞 |
| U10 evidence and rollback | 已记录，documentation-only commit can be reverted, actual revert not executed |
| U11 selection | 本单元无新增测试节点，existing selection remains registered, not rerun here |

No additional B factual input is required for this unit. B's delivery-aware reader composition, production report publication configuration, Presence direct-observation authority, complete U7/U9, deployment, live Unreal and full siege remain outside this measured workload. M3-2 stays open. Measurement and coordination records are published on A's branch with H-A-565 and the December 7 daily entry.
