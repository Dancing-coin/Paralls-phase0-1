# M5-5 H7 Production completion evidence source-contract evidence

Date: 2026-12-13  
Scope: `gameplay.construction_production.work_completion_evidence_recorded`.  
Classification: direct source-contract evidence. The original `unmapped` join status is preserved.

## Direct writer evidence

`ConstructionProductionAuthority` declares the principal `actor_gameplay.construction_production_domain`. `record_completed_work_evidence` writes one event on `gameplay:construction_production:{facility_ref}` after validating that the referenced run is completed, the contribution was committed at run start, the evidence reference is canonical, and the expected stream revision is current.

The event carries `evidence_ref`, `run_ref`, `facility_ref`, actor/assignment/work-order identity, contribution digest, production-completed evidence kind, completed outcome, verified state, source run-finished event and revision, and observation time. The append uses project scope with actor-scoped visibility `actor:{contribution.actor_ref}`, a current-head read/write fence, the finished-event revision pin and a redacted actor outbox receipt. Exact idempotency replay validates the owner receipt and payload fields before returning a duplicate.

## Reader and replay evidence

`ConstructionProductionAuthority.completed_evidence_view_for` provides owner and actor-scoped views with source revision vectors and projection hashes. Population Continuity admits the event as a bounded production evidence source, and the store projection assembler validates global sequence, scope and stream revision continuity. The Bakery mirror reads it as a source row. The focused tests verify full replay and checkpoint-plus-tail equivalence, actor isolation, owner visibility, corrupt receipt rejection and zero-write failures.

## Classification boundary

The owner-input row uses `source-contract-evidence` while retaining `evidence_status=unmapped`. No exact Pack FactType, central EventSchema registry declaration or authenticated L3 producer capability was found. No FactType identity, primitive or schema identity was inferred from the runtime principal, event prefix or reader behavior.

Focused production completion, wage consumer, Bakery reclosure and Population store-projection tests returned `44 passed, 2 warnings`. Raw output is `F:/paralls-verification/thread-a/h7-production-completion-evidence-tests-20261213-01/pytest.log`.
