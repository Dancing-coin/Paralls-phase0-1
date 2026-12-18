# M5-5 H7 Construction Job source-contract evidence

Date: 2026-12-13  
Scope: `construction_job_started@1`, `construction_job_completed@1` and `construction_job_failed@1`.  
Classification: direct source-contract evidence. All three original `unmapped` join statuses are preserved.

## Shared owner and stream contract

The three event literals are appended by `ConstructionProductionAuthority` under `actor_gameplay.construction_production_domain` to `gameplay:construction_production:plot:{plot_ref}` with project visibility. Each event uses `job_ref` as its job identity and carries plot and blueprint binding. `ConstructionProductionProjector` validates the event family, stream, privacy, job identity, plot revision and lifecycle predecessor, then rebuilds the job projection. Full replay and checkpoint-plus-tail projection are exercised by the runtime tests.

The source-controlled EventSchema bundle declares version `1` for each event with separate digests: `sha256:construction:job-started:v1`, `sha256:construction:job-completed:v1` and `sha256:construction:job-failed:v1`. The identities remain three distinct lifecycle facts.

## Started event

`start_construction_job` is the single direct append method. Both the basic Blueprint route and `start_packaged_construction_job` converge on it. The append validates canonical idempotency, placement and overlap, optional package binding pins, permit evidence, and reservation requirements and source evidence. Its payload includes job, plot, blueprint and facility-kind identity, placement and occupied cells, plot revision, reservation references/evidence and optional binding, permit, zoning and construction-content pins. The governed operation descriptor `descriptor:construction-blueprint-placement@1` directly names this target event, owner, target plot-stream pattern, project scope and checkpoint/full replay readers. The descriptor does not establish a Pack FactType mapping.

## Completed event

`complete_construction_job` is the only direct append method found. It accepts only a projected job in `started` state at its pinned plot revision and emits the completed terminal event with the job, plot and blueprint bindings, plot revision, reservation evidence and applicable package/permit/content pins. The idempotency key is derived from job and plot revision. Duplicate replay validates the event type, command/transaction, causation/correlation and job/plot/revision coordinates. The projector accepts completion only after a matching started job and preserves its binding and reservation evidence.

## Failed event

`fail_construction_job` is the only direct append method found. It accepts only a projected started job at its pinned plot revision and a non-empty failure reason. The event repeats job, plot and blueprint bindings, reservation evidence and applicable package/permit/content pins, and records terminal policy `v1_terminal_no_compensation`. The idempotency key is derived from job and plot revision. Duplicate replay checks the expected event family, command/transaction and failure reason. The projector requires a matching started job, valid source coordinates and the no-compensation terminal marker before setting status to `failed`.

Completed and failed are separate mutually exclusive terminal events. The projector rejects either transition if the job is not `started`; neither event is treated as a writer for the other.

## Classification boundary

The three owner-input rows use `source-contract-evidence` while retaining `evidence_status=unmapped`. The EventSchema declarations and the started-event operation descriptor do not provide exact Pack FactType mappings for the three lifecycle facts. No canonical FactType, primitive or producer capability was inferred for completed or failed. No other direct writer or external job consumer was found in the runtime search.

Focused Construction Job runtime, EventSchema, Construction runtime, facility operation and lifecycle tests returned `62 passed, 1 warning`. Raw output: `F:/paralls-verification/thread-a/h7-construction-job-source-contract-tests-20261213-01/pytest.log`.
