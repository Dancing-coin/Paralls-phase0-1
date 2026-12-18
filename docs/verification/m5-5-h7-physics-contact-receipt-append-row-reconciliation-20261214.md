# M5-5 H7 Physics Contact Receipt append-row reconciliation

Date: 2026-12-14  
Scope: `PhysicsContactReceiptAuthority.record` at `backend/app/gameplay/physics_contact_receipt.py:158`, its production `street_combat_attempt` caller, idempotent replay/read paths, and current registry evidence.  
Classification: current-source writer and reader trace. No runtime, schema, Pack, Owner declaration, or shared append-boundary code changed.

## Append selection and caller path

`record` first verifies the registered physics authority signature and receipt pins against the `ActionAttempt` and target incarnation. Failed verification returns a typed rejection without appending. For a verified receipt, it computes an authority/actor/connection-epoch/attempt key and checks the existing idempotency record. An exact prior result returns the committed event as a duplicate replay. A conflicting prior payload returns a zero-write conflict. Only a verified request with no prior record reaches `GameplayEventStore.append_batch`.

The `event_specs` tuple contains exactly one constant, `PHYSICS_CONTACT_RECEIPT_EVENT`, whose value is `gameplay.combat.physics_contact_receipt_recorded`. The shared atomic-batch helper sets schema version 1 and project visibility. The principal is `authority:combat:physics-contact-receipt`, and the stream is `gameplay:combat:physics-contact:{digest}`. This durable evidence records authenticated physical contact input, separate from the later embodied settlement and Threat events.

`main.py` reaches the writer from `street_combat_attempt` after validating the WebSocket session and connection epoch, resolving the active admitted encounter and matching current combat source incarnations/events, and parsing the receipt. The handler rejects an uncommitted receipt before calling the combat settlement adapter. `CombatDurableAdapter` may later embed the supplied receipt in `gameplay.combat.embodied_settlement_recorded`; that is a separate writer and does not add another contact-receipt candidate.

`receipt_for_attempt` reads the existing idempotency result and validates its transaction ownership and event. The world replay participant checks the event's principal, schema version, stream prefix, and receipt payload. These are read/replay references.

## Registry evidence

The event already exists once in the owner-input registry as `unmapped`. The direct current Stormnight EventSchema factory lookup has no v1 registration. Joining the exact event against all six current `GovernedAuthorityContractCatalog` partitions returned zero contract refs. Exact Pack FactType mapping is absent. The candidate remains `unmapped`, and all canonical mapping fields remain blank. The existing candidate is updated with this producer, source boundary, stream, version, and visibility evidence. No duplicate event candidate was added.

## Snapshot reconciliation

Append snapshot `20261214-47` retains the 271 source rows and changes only `physics_contact_receipt.py:158` from snapshot `20261214-46`. The paired owner-input snapshot remains at 393 unique events across 26 columns. Its status counts remain 14 canonical-evidence, 175 contract-only, and 204 unmapped, with the existing contact-receipt candidate updated in place.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-47/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-47/owner-input-template.csv`

## Verification and limits

Focused contact-receipt, street-combat transport, and combat replay-participant tests returned `37 passed, 5 warnings` on Python 3.13.5. Harness `docs` passed all six checks and cleanup. `git diff --check` passed with existing CRLF conversion notices, and `.harness` remained clean. The full backend and Harness `all` remain unverified. This trace resolves one append row only. H7 candidate-to-owner closure, canonical Owner/FactType mapping, producer capability, shared append-boundary enforcement, integration, deployment, and Architecture v2 acceptance remain open.
