# M5-5 H7 Post-P5 contracts append candidate trace

Date: 2026-12-13  
Scope: resolve three append rows in `PostP5Authority` and reconcile their persisted event candidates.  
Classification: current-source writer-path audit and focused tests. No runtime, EventSchema, Pack, Owner declaration, or shared append boundary changed.

## Resolved append rows

| Source row | Persisted event candidates | Writer-path evidence |
| --- | --- | --- |
| `post_p5_contracts.py:218` `submit_f1a` | `post_p5.f1a.effect_applied`; `post_p5.f1a.time_requested` | Appends the effect event and conditionally appends the time-request event when a validated time request is present. |
| `post_p5_contracts.py:282` `submit_f1b` | `post_p5.f1b.projection_published` | Appends one fixed proposal-derived projection event after scope, retention, revision, conflict, and visibility filtering. |
| `post_p5_contracts.py:318` `decide_package` | `post_p5.f1c.package_stage`; `post_p5.f1c.package_activate`; `post_p5.f1c.package_rollback` | Appends the requested lifecycle event for stage, activate, or rollback. Preview returns a projection without an append. The action parameter is bounded by `Literal["preview", "stage", "activate", "rollback"]`; state and permission checks reject invalid lifecycle transitions before the append. |

The `_with_outbox` helper enriches the constructed batch with a scoped projection outbox entry. It does not define a second event source. Replay methods read the three `post_p5.f1*` prefixes and are reader paths. Current `backend/app` search found no callers to the three writer methods outside their definitions. The focused tests invoke all six candidate event paths, including conditional time request and package stage/activate/rollback.

## Candidate registry evidence

Added six unique event candidates to the cumulative H7 owner-input CSV. Exact searches across the six governed-contract partitions, EventSchema declarations, Stormnight factory, and Pack FactType sources found no mappings for these names. The owner-input status for all six remains `unmapped`. Canonical Owner, FactType, primitive, EventSchema, stream, producer capability, and transaction fields remain blank. The input proposal owner, projection actor, and package principal are source-level values and do not establish canonical owner mappings or authenticated L3 producer capability.

The cumulative owner-input CSV now has 284 unique event rows across 26 columns. Status counts are 11 `canonical-evidence`, 155 `contract-only`, and 118 `unmapped`. Existing catalog counts remain unchanged.

Created append-payload snapshot `20261213-09` from `20261213-08`. It retains 271 unique source keys and updates only the three Post-P5 append rows.

## Verification and limits

Python 3.12.2 `test_post_p5_complete_contracts.py` returned `13 passed, 2 warnings`. It covers the six candidate append event paths, idempotency, rejection, permission behavior, and full/checkpoint-tail replay.

This resolves three append source rows. It does not establish production app callers, canonical Owner/FactType mapping, authenticated producer capability, shared append-boundary enforcement, the remaining H7 append-site families, full backend acceptance, Harness `all`, or M8.

Evidence snapshots:

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261213-09/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261213-09/owner-input-template.csv`
