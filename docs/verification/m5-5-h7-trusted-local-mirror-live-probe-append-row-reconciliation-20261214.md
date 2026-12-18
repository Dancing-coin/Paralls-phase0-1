# M5-5 H7 trusted-local mirror live-probe append-row reconciliation

Date: 2026-12-14  
Scope: the append attempts at `backend/app/main.py:3310` and `backend/app/main.py:3497`, their current route callers, and H7 mapping evidence.  
Classification: current-source append-batch trace. No runtime, schema, Pack, Owner declaration, or shared EventStore code changed.

## Source rows

The prediction-reject route at line 3310 requires an existing resource stream, then attempts a `gameplay.resource.adjusted` event with expected revision `head - 1`. The append must return a revision rejection. The route compares event counts before and after and returns `mutation_count=0`. This row resolves to an attempted zero-write path with no committed domain event.

The trusted-local live-probe helper at line 3497 selects a batch from current stream heads. An empty lifecycle stream adds `gameplay.state_group.materialized` and `gameplay.state_group.enabled`. An existing lifecycle stream removes those two events from the batch. An empty resource stream selects `gameplay.resource.materialized`; an existing resource stream selects `gameplay.resource.adjusted`. The combined batch has one resource delivery outbox entry. That entry is delivery metadata. Current first-probe, reconnect-probe, and prediction-confirm routes call this helper.

This direct verifier-route batch is a separate writer path from Patch Lifecycle planning and StateGroup lifecycle authority. Its source streams and transactional purpose remain distinct from generic resource domain operations. Exact Owner, FactType, stream, and capability identity remain unresolved in H7.

## Registry and snapshot evidence

The current central Stormnight EventSchema registry and governed contract/descriptor catalogs have no exact matches for the four live-probe event types. Exact Pack FactType search also returned no matches. The existing `state_group.materialized`, `state_group.enabled`, `resource.materialized`, and `resource.adjusted` owner-input candidates retain their existing `unmapped` status and canonical fields. Their decision notes now include the verifier-route evidence.

Append snapshot `20261214-63` carries forward 271 rows and resolves only `main.py:3310` and `main.py:3497`. The owner-input snapshot remains at 424 unique events with status counts 19 `canonical-evidence`, 176 `contract-only`, and 229 `unmapped`.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-63/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-63/owner-input-template.csv`

## Verification and limits

- Source and route search confirmed both paths and distinguished the stale-revision rejection from the accepted commit flow.
- A live Python probe of current central schema and governed contract/descriptor catalogs returned no exact matches. Pack exact-name searches returned no matches.
- Snapshot reconciliation confirmed 271 append rows, exactly two updated source rows, 424 unique owner-input events, and no new candidates.
- Static-only audit. No focused pytest suite was run. Harness `docs` passed all six checks and cleaned up its run directory, exit `0`, run ID `bd47877fcc6042ba8924121b0e073b60`.
- `git diff --check` passed with existing line-ending conversion notices. `.harness` received no run artifacts.

This resolves two H7 append rows. Broader H7 inventory, canonical Owner and FactType mapping, producer capability, shared append-boundary enforcement, full backend verification, Harness `all`, and Architecture v2 acceptance remain open.
