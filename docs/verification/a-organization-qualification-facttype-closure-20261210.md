# Organization qualification FactType closure

Date: 2026-12-10
Status: static source and formal-contract audit. No runtime changes or tests in this unit.

## Authoritative classification and current writer

The read-only formal Owner definition classifies Organization / Military as `native`, because succession, authority scope, roster and plans require domain resolvers. The project owner had separately authorized qualification commands to be signed only by Organization authority. `OrganizationQualificationAuthority.record` uses `OGS_ORGANIZATION_PRINCIPAL_REF`, checks the current authoritative tick, exact expected stream revision and successor link, and appends `gameplay.organization.membership_qualification_recorded@1`. The payload records organization, subject, selector, granted/revoked/unknown state, effective tick interval, recorded tick, source stream/revision and superseded event. `event_time` is the recorded tick.

The stream function is `gameplay:organization:{organization_ref}:qualification:{len(subject_ref)}:{subject_ref}:{len(selector)}:{selector}`. This isolates each organization/subject/selector history and supports its current history reducer, but it is not the formal FactType ID shape shown by the v2 packs. Formal EventSchema §2 says `stream_id = FactType ID`. A FactType declaration for this write therefore needs an explicit legacy stream/migration contract before it can truthfully claim standard 2 compliance.

## Schema discovery, graph projection and readers

`organization_qualification_event_schema.py` declares schema version 1. `create_stormnight_event_schema_registry` calls its registration helper. `gameplay_schema_event_types()` discovers domain `*_event_schema.py` declarations, `app.models.fact_type.FactTypeRegistry` loads those event names, and `main.py` subscribes the AuthorityGraphProjector to every discovered gameplay event type. The projector maps an event type to its second namespace component, which is `organization` for this event. This is a static registration/subscription path. It does not prove that a committed `GameplayEvent` from this writer is converted and delivered to the separate `AuthorityEvent` bus in production.

`read_as.py` calls `qualification_at` for the Morale and Presence paths. The historical evaluator validates every event, transaction receipt, revision chain, event time and stream head, then returns allowed/denied/unknown for the requested `as_of_tick`. Its direct source is the Organization qualification stream. No organization qualification FactType pack declaration or L3 Organization declaration was found in the current pack/registry inventory. `REGISTERED_OWNER_IDS` containing Organization is only an allowlist entry and does not satisfy the declaration requirement.

The current focused test file contains grant/revoke/expiry/unknown, malformed organization reference, durable reopen, checkpoint+tail replay and receipt-corruption vectors. This audit did not execute those tests and does not cite them as current verification results.

## Target-two closure status

| Requirement | Evidence | Status |
|---|---|---|
| Owner classification | Formal Owner table says Organization is native. | Formal classification available. |
| Owner declaration | `fact_type_registry.py` declaration map has no Organization declaration; existing Organization writes include more than qualification. | Missing. A complete declaration needs full Organization writes, denies, invariants, commands, resolvers, reads and scope. |
| FactType identity | No qualification FactType pack found. Existing stream differs from the formal `stream_id = FactType ID` contract. | Missing and requires migration decision. |
| EventSchema registration | Qualification v1 declaration and central schema-factory call exist. | Static source-registered. Store enforcement and production main-store enforcement not proven. |
| P-3 graph discovery | Event name is discovered from schema declarations and included in main's typed subscriptions. | Static route only. Committed GameplayEvent-to-AuthorityEvent delivery not verified. |
| Historical qualification read | Runtime reducer and focused tests cover historical status/replay paths. | Code/test inventory only in this audit. |
| Subject-facing authorization | Morale and Presence selectors call `qualification_at`. | Static call-site evidence; end-to-end qualification visibility and actor/session authorization not covered here. |

## Next action and migration constraint

Keep the current v1 event meaning and its historical reader. Before declaring a FactType or changing the stream, agree a versioned migration contract that preserves old histories, idempotency receipts, checkpoint source revisions and the effective-time ordering. The smallest safe input is the Organization fact owner’s approved mapping for qualification FactType ID, scope and visibility, canonical stream ID, v2 event/schema version, and legacy v1 read/revision mapping. After that, implement the pack/declaration slice and add a production graph-delivery test through the real bus adapter. This is recommended because the current reader behavior is explicit, but the stream contract cannot be inferred from the principal name.

Source locations: `organization_qualification_runtime.py:25-60,61-123,141-198`; `organization_qualification_event_schema.py:1-13`; `event_schema_registry.py:529-560`; `fact_type_registry.py:12-117`; `models/fact_type.py:64-105`; `services/authority_graph_projector.py:20-105`; `main.py:2377-2394`; `read_as.py:287-345`; formal documents `04-Owner/01-Owner定义.md`, `02-原语/04-事件schema规格.md`, `03-事实类型/01-FactType定义.md`.

## Stream migration decision options

The following are alternatives, not adopted behavior:

1. **Keep the legacy stream as a documented exception.** No data migration is needed, but the Organization qualification FactType remains outside the formal `stream_id = FactType ID` contract. This does not close target-two standard 2 and is not recommended as the final state.
2. **Recommended: introduce a canonical FactType stream with an explicit cutover event and dual-history read.** Freeze the legacy v1 stream at its recorded head. The first event on the canonical stream records the legacy stream reference, frozen revision, cutover tick and state needed to validate the migration boundary. Historical queries before cutover read the legacy v1 timeline; later queries combine that frozen history with canonical-stream events ordered by recorded/effective tick and global sequence. Preserve old receipts and validate the migration event as a new schema version. This requires the Organization Owner to approve the cutover payload and precedence rules before implementation.
3. **Rewrite or relocate old events into the canonical stream.** This would require storage-level event identity/revision/receipt migration and risk changing global sequence and replay history. It is outside the current A worktree-safe boundary and is not recommended.

Decision requested: approve option 2 as the migration direction, or select another route. Until the stream identity and historical precedence are decided, do not add a FactType declaration that claims the current legacy stream is already v2-compliant.

## 2026-12-11 collection-stream identity follow-up

The project lead selected one `collection_ref` stream per Organization, alongside the previously selected canonical FactType stream, explicit cutover and dual-history reads. The stream shape is `fact:organization:<scope_id>:membership_qualification`; the scope must map one-to-one to the complete `organization_ref`.

Static source checks found:

- `QualificationCommand.expected_revision` is currently compared with the count of events in one legacy organization/subject/selector stream. `QualificationRecord.source_revision` is the corresponding per-key stream revision. The idempotency digest includes `expected_revision`.
- Each legacy append has one event and one durable transaction receipt. `replay_duplicate` addresses the receipt by Organization principal and idempotency key. SQLite stores the transaction batch, event stream revision and receipt together. No receipt rewrite or migration API was found.
- `ProjectionCheckpoint.source_revision_vector` is keyed by stream ID, and `last_global_sequence` records the replay boundary. Existing qualification tests exercise generic checkpoint-plus-tail equivalence, not checkpoint-backed `qualification_at` reads.
- Legacy event order is validated by `global_sequence`; the legacy reader validates the entire per-key stream, transaction receipt, event time and head before returning a status.

Recommended unresolved contract for owner review: derive `scope_id` as `org-` plus the full lowercase SHA-256 of a versioned, domain-separated encoding of the complete `organization_ref`. Keep the full reference in every canonical event and require it to match the requested Organization during replay. This is compact and deterministic, while the payload check makes a hash collision fail closed. Preserve command `expected_revision` and payload `source_revision` as per-key logical revisions for backward compatibility. Use the canonical stream's envelope revision and append CAS for collection ordering. This recommendation is pending owner confirmation and has not been implemented.

Before runtime migration, the cutover schema still needs explicit fields for the legacy stream reference, frozen legacy head revision, last legacy event ID, Organization/subject/selector key, and recorded tick. A cutover must not rewrite old events or receipts. The dual-history reader must validate each frozen legacy prefix, validate canonical stream continuity, and order applicable records by effective/recorded tick with persisted global sequence as the tie-breaker. The exact same-tick rule remains to be confirmed from the formal EventSchema contract and existing consumers before coding.

Source locations checked: `organization_qualification_runtime.py:25-60, 61-123, 141-198`; `models.py:169-190`; `event_store.py:220-286, 420-530, 647-733, 1339-1385, 1491-1493`; `test_organization_qualification_runtime.py:272-312, 359-380`. These are static checks against the current mixed A worktree. No migration code or tests were added in this follow-up.

## 2026-12-10 P-3 outbox delivery verification and migration decision

The project lead selected the canonical FactType stream with a cutover event and dual-history reads. This authorizes that migration direction. The canonical FactType ID, cutover payload, ordering for equal effective ticks, and legacy receipt/checkpoint validation fields still need to be derived from the formal schemas and existing persisted data before implementation.

The prior static gap in graph delivery was reproduced and fixed in the A working tree. `OrganizationQualificationAuthority.record` now attaches a project-audience `GameplayOutboxEntry` to the same atomic batch as the qualification event, using the registered qualification event type as the topic. A new test writes through the authority, dispatches the transactional outbox through `InMemoryAuthorityEventBus`, and verifies an Organization causal-event projection.

RED result: `1 failed` because `dispatch_pending()` published zero entries. GREEN command `D:\python\python.exe -m pytest -q backend/tests/test_organization_qualification_runtime.py` returned `41 passed, 1 warning, exit 0`. Python `3.12.2` and `app.__file__` under the A worktree were checked with `PYTHONPATH` set to that worktree's `backend`. Raw output is in `F:/paralls-verification/thread-a/a-organization-qualification-outbox-20261210-01/`.

This verifies the current A-worktree authority → transactional outbox → in-memory bus → graph projector test path. It does not verify the production ASGI dispatcher lifecycle, a durable graph adapter, a clean checkout, a submitted commit, or integration. The outbox change does not fix the legacy stream identity mismatch or provide an Organization FactType declaration/Pack.
