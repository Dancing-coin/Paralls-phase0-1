# M5-5 H7 Soul Fact Authority append-row reconciliation

Date: 2026-12-14  
Scope: `SoulFactAuthority.settle` at `backend/app/gameplay/soul_fact_runtime.py:173`, its registration-selected issue/revoke event set, direct callers, replay readers, and registry/catalog evidence.  
Classification: current-source append-batch trace. No runtime, schema, Pack, Owner declaration, or shared append-boundary code changed.

## Append selection and caller paths

`settle` selects exactly one event from the registration kind and request operation. `kind` is constrained to `link`, `grant`, or `protection`; `operation` is `issue` or `revoke`. The resulting event set is `soul.fact.link.issued`, `soul.fact.link.revoked`, `soul.fact.grant.issued`, `soul.fact.grant.revoked`, `soul.fact.protection.issued`, and `soul.fact.protection.revoked`. Each event appends to `gameplay:soul:fact:{world_ref}:{actor_ref}` with schema version 1 and `authority_only` visibility.

Missing registration, stale revision, invalid lifecycle transition, missing incarnation anchor, invalid Presence or anchor receipt, and conflicting source cuts reject before append. Exact retries validate and return the prior one-event receipt. Projection, original-receipt validation, and the world replay participant consume the events. No direct current app composition or route invokes `SoulFactAuthority`. `SoulEffectAuthority` constructs it inside a private disposable replay store to validate original Soul Effect history, which is a replay consumer rather than a production Soul Fact writer.

## Registry evidence and mapping boundary

Exact searches found no central EventSchema registration, exact match in any of the six governed-contract catalog partitions, or exact Pack FactType mapping for the six event types. The candidates remain `unmapped`. Canonical Owner, FactType, primitive, schema identity, stream mapping, projection scope, visibility mapping, producer capability, and transaction participants remain unset. The implementation principal, registration kind, observed stream, and `authority_only` visibility do not establish canonical mapping.

## Snapshot reconciliation

Append snapshot `20261214-54` carries forward all 271 source keys from `20261214-53` and updates only `soul_fact_runtime.py:173`. The paired owner-input snapshot grows from 410 to 416 unique candidates, adding the six issue/revoke event types. Status counts are 19 `canonical-evidence`, 175 `contract-only`, and 222 `unmapped`. No duplicate event keys were found.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-54/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-54/owner-input-template.csv`

## Verification and limits

`test_soul_fact_owner.py`, `test_soul_replay_participant.py`, and `test_soul_effect_owner.py` returned `60 passed, 1 warning`. Harness `docs` and final diff checks are recorded in the A board. Full backend, Harness `all`, shared append-boundary enforcement, canonical H7 identity closure, integration, deployment, and Architecture v2 acceptance remain open.
