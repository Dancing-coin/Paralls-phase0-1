# M1-5 Temporal Process work selection

## Delivery

- Shared helper temporal_process_work is in backend/app/gameplay/process_runtime.py.
- Code commit 5009719d72999a44eb08d50d7a2c5ac7de78582c; selection metadata is pinned in 8658c0aca0c22f71da7c9feee6043a40188890ef.
- The initiating domain Owner remains authoritative for resolving its versioned tick policy, exit condition, uncompleted scheduled_world_tick candidates, source revision vector and Pool settlement. The shared helper rejects malformed or duplicate tick identities and cross-timeline work, filters candidates after the confirmed cutoff, suppresses interrupted and terminal processes, and delegates deterministic budgeted ordering to select_temporal_work.
- This slice does not persist next_tick, evaluate an exit condition, authorize a clock grant, issue Pool commands, validate a Pool receipt, or commit a Process step. No EventSchema, event type or domain writer changed. P-3 does not apply to this slice.

## Verified

Environment is Python 3.12.2, SQLite 3.43.1. app.__file__ resolves to F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py.

The command `D:/Temp/paralls-g0-py312/Scripts/python.exe -m pytest backend/tests/test_process_runtime.py backend/tests/test_status_temporal_consumer.py backend/tests/test_infra_ecology_process_lifecycle.py backend/tests/test_infra_ecology_drought_process.py backend/tests/test_ecology_temporal_consumer.py backend/tests/test_ecology_temporal_replay_participant.py -q` returned 76 passed, 2 warnings in 1.83s, exit 0. Raw command environment and output are F:/paralls-verification/thread-a/m1-5-temporal-process-20261203-02/environment.log and focused.log.

The new selection returned selected=5 problems=0 improvements=0, exit 0, on implementation commit 5009719d. Five frozen selections returned zero differences across 1,169 selected occurrences. All 99 registered selections returned zero differences across 747 selected occurrences. Raw outputs and per-selection logs are under F:/paralls-verification/thread-a/m1-5-temporal-process-20261203-02/, with totals in selection-summary.csv.

A full backend run on 8658c0aca0c22f71da7c9feee6043a40188890ef used D:/Temp/paralls-g0-py312/Scripts/python.exe -m pytest backend/tests -q --basetemp F:/a-pfull-1203-02/pytest. It exited 1 with 4 failed, 11065 passed, 2 skipped, 2 xfailed, 227 warnings in 1395.48s. The runner result reports source_unchanged=true and changed_sources=[]. The four nodes exactly match the prior short-path full run at fe8d4b72, before this code slice: missing optional tokenizers, two Godot headless GDScript type resolution probes, and Population cold-ready resource ratio. The cold-ready report records 394/458 SQL rows, 277657/341020 SQL payload bytes, and ratio above its 1.1 threshold. These failures remain unmodified.

Raw full output, command/environment, source fingerprints and result are in F:/paralls-verification/thread-a/m1-5-temporal-process-full-20261203-01/. TEMP, TMP, TMPDIR and pytest base directory were under short F-drive paths.

## U1–U11

| Unit | Status |
|---|---|
| U1 Owner authorization and its revision authority | Not implemented here; stays with initiating Owner |
| U2 durable next_tick and lifecycle projection | Not implemented |
| U3 Process EventSchema registration | No new event types; domain schemas unchanged |
| U4 shared deterministic tick selection | Verified for supplied Owner-resolved candidates |
| U5 atomic Pool settlement and receipt-driven step advance | Not implemented |
| U6 caller integration | Focused compatibility only; no production temporal caller added |
| U7 visibility and subject reads | Not changed or verified by this slice |
| U8 versioned Process/tick/exit package resolution | Not implemented |
| U9 regression | Frozen and registered selections zero-difference; full backend has four failures |
| U10 evidence | Recorded here and in the A daily/handoff |
| U11 temporal regression selection | Added docs/verification/selection/m1-5-temporal-process.json, five meaningful nodes |

## Remaining M1-5 work

The temporal Process path still needs a durable next-tick source derived from committed Owner facts, versioned tick/exit resolvers, authorized consumer integration, Pool request and receipt validation, recovery after partial two-Owner commit, and a domain adapter. Status is the next candidate in the plan, with its domain runtime outside A's shared-mechanism ownership. Ecology needs a registered-Owner decision before migration. The required third family and remaining lifecycle commands are not complete. Harness all, deployment, production Gate values, live Unreal transport, complete siege and replay scaling remain unverified.
