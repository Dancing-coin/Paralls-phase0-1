# Machine first-domain candidate audit

Date: 2026-12-11

## Candidate: LifeState

LifeState has a registered Machine definition and a stewarded Owner classification. Its existing authority has identifiable streams and revisions: `gameplay:character:life:{actor_ref}`, Population activation, Presence spawn, and case-death confirmation. It also has source receipt and pinned-revision checks.

## Why it is not yet a generic Machine writer candidate

The current LifeState authority writes the persisted event `gameplay.character.life_state_changed@2` with established payload and principal semantics. The generic Machine writer contract requires `machine.transitioned@2`, `machine.pending@1` and `machine.locked@1` fields. Reinterpreting or replacing the LifeState event would change an existing persisted event meaning, while adding a second writer would create competing truth. The existing LifeState Pack intentionally uses the Machine definition as a stewarded rule source, not a generic Machine event writer.

## Result

LifeState is a complete source-contract candidate for a future versioned adapter, but it cannot be used as the first generic Machine durable writer without an approved migration event/version and reader strategy. No runtime change was made. This confirms the Machine writer blocker is a semantic migration decision, not a missing call site.

## Candidate: Facility Gate latch

Facility Gate has a production append path and explicit condition revision, but its Pack and runtime intentionally register `gameplay.machine.transitioned@1` with the historical `{from,to}` payload. It is therefore a domain-specific v1 reader/writer and cannot satisfy the generic Machine v2 writer contract without a versioned event and dual-read migration. It remains excluded from generic writer implementation.

## Candidate: Information and ReferenceData

The Information report FactType is declared as a Machine but persists `gameplay.information.siege_report_published@1` as a terminal published fact. ReferenceData dataset status is declared as a Machine but persists `gameplay.reference_data.dataset_registered/corrected/revoked` events and has an authority-only reader. Neither path uses the generic Machine transitioned/pending/locked schema, and both already have owner-specific payload and visibility semantics.

They therefore require an explicit versioned Machine event migration before serving as generic writer examples. No existing candidate can be safely adapted without a semantic migration decision.

## LifeState migration options for decision

### Option A: versioned Machine event plus dual-read (recommended)

Add a new `gameplay.machine.transitioned@2` event on the existing LifeState stream. Payload carries `fact_type`, `from`, `to`, `condition_ref`, `condition_revision` and `evidence_refs`. Keep `gameplay.character.life_state_changed@1/@2` immutable for historical reads. The LifeState reader folds the legacy prefix and v2 Machine events in global order, with a cutover marker or source revision fence to prevent concurrent legacy writes crossing the cutover. New writes use one authority and one transaction. The old event is never rewritten.

Tests required: legacy-only read, v2-only read, mixed prefix-plus-tail read, stale source revision zero writes, duplicate receipt replay, invalid transition rejection, checkpoint plus tail equality, durable reopen, and private read/session behavior.

### Option B: compatibility adapter only

Keep `gameplay.character.life_state_changed@2` as the sole durable event. Add a Machine adapter that translates the existing payload to an in-memory `MachineDecision` for evaluation and replay. This avoids a migration event, but it does not satisfy the formal requirement that generic Machine durable events and checkpoints be persisted, and it cannot prove generic Machine writer acceptance.

### Option C: defer

Do not add a Machine writer until another domain provides an already versioned Machine v2 event contract. Existing LifeState evidence remains domain-specific only.

### Recommendation

Choose Option A if M1-6 must close through LifeState. Choose Option C if the project does not authorize a new LifeState persisted event. Option B is suitable only as an interim evaluator compatibility layer and should not be marked as M1-6 completion.
