# M5-5 H7 Population profile-region assignment append-row reconciliation

Date: 2026-12-14  
Scope: `ProfileActivationAuthority.assign_profile_region` at `backend/app/population_continuity/activation.py:799`, its fragment-to-batch flow, caller boundary, and H7 registry evidence.  
Classification: current-source append-batch trace. No runtime, schema, Pack, Owner declaration, or shared EventStore code changed.

## Event writer evidence

`assign_profile_region` validates the Activation command authority, registered active profile, committed project-visible Ecology region evidence, and both the Population activation and Ecology stream revisions. It builds an `OwnerAuthorizedFragment` with one `population.activation.region_assigned` event on `population:{world_ref}`. `AppendDerivedSettlementRecipe.from_fragments` binds the fragment into the one-event batch submitted to `append_batch`.

The batch adds a scoped-projection outbox entry for delivery. Exact idempotency replay returns the prior committed event without a second append. Invalid authority, profile, Ecology evidence, replay receipt, revisions, or append result returns a rejection without committing this event. Projection rebuilds and Survival reads of the assignment are consumers.

Current `backend/app` search found no caller of `assign_profile_region`; direct calls occur in tests. The event candidate already existed as `unmapped` from source-contract tracing.

## Registry and snapshot evidence

The current central Stormnight EventSchema registry, governed contract and descriptor catalogs, and exact Pack FactType search have no exact match for `population.activation.region_assigned`. The existing source-observed Population stream pattern and project visibility are retained. Canonical Owner, FactType, and producer capability remain unset.

Append snapshot `20261214-64` carries forward 271 rows and updates only `population_continuity/activation.py:799`. The paired owner-input snapshot remains at 424 unique candidates, with status counts 19 `canonical-evidence`, 176 `contract-only`, and 229 `unmapped`. No event candidate was added.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-64/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-64/owner-input-template.csv`

## Verification and limits

- Source and caller search confirmed one operation-selected event in the fragment, recipe, and committed batch path.
- A live Python probe of current central schema and governed contract/descriptor catalogs returned no exact match. Pack exact-name search returned no match.
- Snapshot reconciliation confirmed 271 append rows, one updated source row, 424 unique owner-input candidates, and no new event candidate.
- Static-only audit. No focused pytest suite was run. Harness `docs` passed all six checks and cleaned up its run directory, exit `0`, run ID `d16f17de73c1429ca4dd70070237ef7b`.
- `git diff --check` passed with existing line-ending conversion notices. `.harness` received no run artifacts.

This resolves one H7 append row. Broader H7 inventory, canonical Owner and FactType mapping, producer capability, shared append-boundary enforcement, full backend verification, Harness `all`, and Architecture v2 acceptance remain open.
