# M1-5 production Process scheduler-wiring audit

Date: 2026-12-17

- Worktree: `G:/codex-temp/paralls-v2-thread-a-bond-20261121`
- Branch: `thread-a/ownership-bond-followup-20261121`
- HEAD: `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`, with the existing dirty A worktree preserved.
- Method: source search and bounded caller tracing. No runtime or test source changed. No test was run specifically for this read-only audit.

## Findings

1. `temporal_process_work` is defined in `backend/app/gameplay/process_runtime.py:50` and is exercised by `backend/tests/test_process_runtime.py`. A repository-wide exact-name search found no production caller. This establishes only the current in-repository direct-call result, not external or dynamically assembled caller completeness.
2. The production Process adapter maps Production Owner start/finish/failure batches into lifecycle events in `backend/app/gameplay/production_process_runtime.py`. `ConstructionProductionRuntime._append_run_batch` adds those events to an Owner batch when `track_process` is true. This is receipt/lifecycle coupling to package execution, not a general scheduler dispatch path.
3. The active production cadence path is `main._build_population_driver` -> `PopulationCadenceDriver.on_confirmed_time` -> `advance_confirmed`, which calls Bond, Status, Ecology and Economy consumers plus resource recovery. No Process consumer is registered in that callback. `PopulationCadenceDriver` commits its tick before invoking this callback.
4. Production scheduling therefore remains unimplemented in the reviewed current source. The code does not establish a Process tick namespace, a separate scheduler owner, dispatch authorization, pause/handoff semantics for generic Process instances, or the domain-authoritative Pool settlement inputs.

## Source fingerprints

- `process_runtime.py` SHA-256 `83208CF7981319EA718270A9691899B3873DE78D309717811A205768E6522E4D`
- `production_process_runtime.py` SHA-256 `A1226BCBE6AFB7517F144D092DEFC3088FF3322EA68F352749B8B709B025D9AE`
- `main.py` SHA-256 `E9EA86FF2920B44CD7BD6151196647931F27349F277E8FA855A21C0823549059`
- `population_driver.py` SHA-256 `936C0B337B6BCA72A589D9C8E3A759E11077E743ABFC79704E091896D14A07AE`
- `construction_production_runtime.py` SHA-256 `E6BD5190CE4ECF65753B2F17F25AE3138E7E2BF22BC04EC76389027AD54AC594`

This read-only audit corroborates the existing M1-5 blocker. It does not choose the missing authority semantics. The board remains the activity ledger for the unresolved inputs and any later implementation.
