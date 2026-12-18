# M5-5 H7 Scripted Mystery case append-row reconciliation

Date: 2026-12-14  
Scope: ScriptedMysteryCaseAuthority._append at scripted_mystery_case_runtime.py:289, its fixed callsite event names, current realtime application path, and registry evidence.  
Classification: current-source writer, reader, replay, and catalog trace. No runtime, schema, Pack, Owner declaration, or shared append-boundary code changed.

## Writer and caller mapping

The dynamic _append helper receives four fixed event names from the case-open/phase-advance, statement, accusation, and outcome methods. Opening and advancing phases share case_opened, so the helper resolves to four unique event types.

main.py constructs StormnightRealtimeSessionService, which delegates its current case flow through these methods. Its _project_events and replay_full/replay_checkpoint_tail consume the case events. Duplicate receipt validation is reader evidence. No other persisted event types are selected by this append row.

## Registry and candidate evidence

The central Stormnight EventSchema factory registers each event at v1.

| Event | Digest |
|---|---|
| gameplay.p5.mystery.case_opened@1 | sha256:stormnight-copper-sanatorium:gameplay.p5.mystery.case_opened@1:v1 |
| gameplay.p5.mystery.statement_recorded@1 | sha256:stormnight-copper-sanatorium:gameplay.p5.mystery.statement_recorded@1:v1 |
| gameplay.p5.mystery.accusation_submitted@1 | sha256:stormnight-copper-sanatorium:gameplay.p5.mystery.accusation_submitted@1:v1 |
| gameplay.p5.mystery.case_outcome_resolved@1 | sha256:stormnight-copper-sanatorium:gameplay.p5.mystery.case_outcome_resolved@1:v1 |

GovernedAuthorityContractCatalog.contracts() has zero exact matches for these events. One separate OwnerOperationDescriptor, descriptor:scripted-mystery-case@1, names all four event types, owner authority:p5:scripted-mystery-case, a stream pattern, and project scope. That descriptor is recorded as source evidence. It is not counted as a GovernedAuthorityContract and does not establish a canonical v2 Owner or FactType mapping. Exact Pack FactType searches found no mappings.

The four candidates remain unmapped with canonical Owner, FactType, primitive, stream identity, scope/visibility, producer capability, and transaction participants unset. Snapshot 20261214-43 also records the registered event name in event_schema_ref for the earlier gameplay.quest.evidence_registered candidate.

## Snapshot reconciliation

Append snapshot 20261214-43 carries forward all 271 source keys from 20261214-42 and resolves only scripted_mystery_case_runtime.py:289 to the four fixed event types.

The paired owner-input snapshot grows from 375 to 379 unique events. Status counts are 14 canonical-evidence, 175 contract-only, and 190 unmapped. It adds the four case candidates and leaves the existing candidate rows otherwise unchanged apart from the Quest evidence schema-ref correction.

- F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-43/append-payload-classification.csv
- F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-43/owner-input-template.csv

## Verification and limits

The focused scripted-mystery case runtime, Stormnight realtime session, EventSchema, and cross-owner replay tests returned 38 passed, 1 warning on Python 3.12.2.

This trace resolves one append row and adds four event candidates. It does not close the remaining append inventory, canonical Owner or FactType mapping, producer capability, shared append-boundary enforcement, full backend verification, Harness all, integration, deployment, or M8.
