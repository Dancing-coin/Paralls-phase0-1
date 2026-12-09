# Six-primitive EventSchema registration matrix — A

## Scope and evidence class

This is a static comparison of the formal v1 primitive names in the Architecture v2 specification with production schema-registration keys and schema-reference aliases in A source `38dd50f7d5cd73a689de4c186462cfd5217c1f30`.

The EventSchema registry stores event type, schema version and digest. Registration alone does not validate payload shape. The matrix therefore reports name/alias reachability only. It does not treat an event registration as proof of a runtime writer, payload validation, replay, or unit DoD.

Formal source line captures: `F:/paralls-verification/thread-a/six-primitives-event-schema-matrix-38dd50f7-20261209-05/formal-primitive-lines.txt` and `formal-schema-lines.txt`.
Code registration line captures: `F:/paralls-verification/thread-a/six-primitives-event-schema-matrix-38dd50f7-20261209-05/code-registry-lines.txt`.

## Matrix

| Primitive | Formal v1 event names | Current production mapping | Coverage classification |
|---|---|---|---|
| Pool | `pool.initialized`, `adjusted`, `reserved`, `released`, `consumed`, `bound_changed`, `threshold_crossed` | Seven `gameplay.pool.*` keys are registered and resolved by `pool@v1`. | **Static name coverage.** The keys align. Registration does not prove all formal invariants or domain rate/scheduler inputs. |
| Machine | `machine.transitioned`, `machine.pending`, `machine.locked` | `machine@v1` resolves only `gameplay.machine.transitioned`, currently produced by Facility/Gate domain code. | **Partial static coverage.** Pending/locked have no production schema keys in the inspected registry. No generic Machine evaluator/runtime was found in the coverage audit. |
| Holdings | `holdings.lot_created`, `reserved`, `transferred`, `consumed`, `split`, `merged`, `lost` | The seven `gameplay.holdings.*` counterparts are registered and resolved by `holdings@v1`. Three additional reservation lifecycle keys are registered. | **Static name coverage.** Canonical seven names are present. Inventory production integration still crosses shared `inventory_runtime.py`. |
| Bond | `bond.granted`, `revoked`, `transferred`, `expired`, `superseded` | Five `gameplay.ownership.bond_*` keys are registered and resolved by `ownership.bond@1`; two legacy right events are also registered. | **Static name coverage.** Detailed transfer schema remains authoritative for persisted events. The high-level summary's `previous_target/new_target` wording remains a separate conflict. |
| Process | `process.started`, `step_done`, `interrupted`, `resumed`, `completed`, `failed`, `cancelled` | Production registers seven domain-scoped `gameplay.construction_production.process_<operation>@1` keys. No generic Process schema alias is in the inspected alias map. | **Domain schema coverage only.** This matches the accepted decision that the initiating domain Owner writes Process events. It does not establish a reusable generic Process registration or production scheduler. |
| Place | `place.occupied`, `vacated`, `departed`, `arrived`, `blocked`, `rerouted`, `intercepted` | `place@v1` resolves only `gameplay.presence.place_passability_changed` and `gameplay.presence.place_passability_confirmed`. | **Generic schema gap.** None of the seven formal Place names has a corresponding generic production registration. Formal docs do not specify the namespaced persisted event IDs or stream scheme. |

## Ownership and next inputs

- Presence/Movement owns Place facts under the current short Owner ID `Presence`. That Owner must provide the persisted event-name mapping, stream identities, source/effective-time and revision rules, and replay/rebuild contract. The spatial-registry provider and cross-domain authority remain unspecified.
- A must not add generic Place registration to `place_event_schema.py` without an ownership assignment. The path is not assigned in `docs/v2-coordination/BOUNDARIES.md`. `event_schema_registry.py` is no longer A-exclusive after M0.5.
- Generic Machine pending/locked event identities, payload rules and evaluator ownership need the participating domain Owner/RulePack contract before a generic runtime is inferred from Facility/Gate.
- Generic Process event IDs are intentionally not inferred from Production's domain-scoped events. Scheduler/tick authority and temporal contracts remain open as listed in the six-primitives coverage audit.
- Pool registered names do not provide a rate, unit, model version, authoritative tick namespace, cadence, or window contract. No rate is inferred.
- Holdings production wiring remains gated by the shared `inventory_runtime.py` boundary. Quantity stays in Holdings and quality stays in Pool.

## Verification

Static comparison only, with no code/schema mutation. Place alias behavior was directly checked by the current-A-source test `test_place_fact_type_schema_reference_resolves_registered_place_events` plus exact-alias resolution: `2 passed, 2 warnings`, exit 0. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were verified. Raw output: `F:/paralls-verification/thread-a/place-event-schema-current-38dd50f7-20261209-04/`.

The other five mappings were established by source inspection and `rg` line evidence only. No payload-wide schema validation suite, full backend, Harness all, integration combination, deployment, live Unreal, or complete siege was run for this matrix.
