# Organization qualification collection-stream cutover follow-up

Date: 2026-12-11

## Confirmed contract direction

The project lead has selected a canonical FactType stream with an explicit cutover event and dual-history reads, and confirmed one `collection_ref` stream per Organization. The intended stream shape recorded in the existing audit is `fact:organization:<scope_id>:membership_qualification`.

The project lead has now confirmed collection granularity, scope encoding and revision semantics:

- One canonical collection stream per Organization.
- `scope_id` is the domain-separated SHA-256 of the complete `organization_ref`.
- Canonical command `expected_revision` and event `source_revision` refer to the Organization collection stream revision. Per-key succession remains an event chain. Existing v1 revisions retain their legacy meaning.

Static review found the existing writer requires strictly increasing `effective_from_tick` for one `(organization, subject, selector)` history. Different keys are read independently, so equal effective ticks across keys do not need a cross-key winner rule. `global_sequence` remains the collection event order. No code or persistent event meaning has yet been changed.

This direction is consistent with the formal FactType rule that one FactType/scope has one revision stream and `stream_id = fact_type_id`. The current `qualification_stream()` still creates a separate legacy stream for each Organization/subject/selector tuple. The stream granularity is confirmed, but its exact scope encoding and revision API remain unresolved.

## Scope identity proposal

The complete `organization_ref` includes separators and a version suffix, so it cannot be inserted unchanged into the four-segment FactType ID. The formal FactType schema requires an entity/collection ID and a total ID length no greater than 128 characters, but does not define an Organization-reference encoding.

Recommended mapping:

```text
scope_id = "org-" + lowercase_hex(SHA-256("paralls:organization-qualification:scope:v1\0" + UTF8(organization_ref)))
```

Every canonical event retains the original `organization_ref`. A reader recomputes the scope ID from that complete reference and fails closed on mismatch. This gives a deterministic bounded scope ID and prevents accidental cross-Organization reads. Alternative is a reversible escaped/base64url reference, which preserves injectivity but can exceed the formal 128-character FactType limit because `organization_ref` has no declared maximum length.

## Revision proposal

Formal FactType CAS requires the expected revision of the FactType stream. Therefore, for the canonical collection stream, the proposed meanings are:

- Event envelope `stream_revision` and payload `source_revision` both equal the collection stream revision.
- New canonical write commands use `expected_revision` as the collection stream head and append with that CAS value.
- Per-subject/selector succession remains linked by `supersedes_event_id`; legacy per-key revisions are validated only inside their frozen legacy histories. Do not carry the old per-key integer forward as if it were the canonical FactType revision.
- Existing receipts remain tied to their original event, stream and idempotency digest. A cutover does not rewrite the legacy stream or its receipts.

This changes the meaning of `expected_revision` for new canonical writes. If callers must preserve a per-key integer contract, introduce a separately named key revision and keep it distinct from the canonical stream CAS revision. That adds a second logical counter and requires an explicit schema field and migration rule. The recommended simpler option is to make the v2 command's `expected_revision` the canonical stream revision and preserve old command replay through the legacy reader.

## Cutover and historical read proposal

1. Freeze each existing legacy key stream at its observed head revision. The recommendation is one cutover marker per `(subject_ref, selector)` key, appended to the Organization collection stream before that key's first canonical write. Each marker records the legacy stream reference, frozen revision, last event ID, key tuple and authoritative cutover tick. This avoids one unbounded collection-wide manifest and leaves other keys available for lazy cutover.
2. Do not mutate old events or receipts. New qualification mutations for a key append only to the canonical collection stream after its cutover marker.
3. `qualification_at` reads the frozen legacy prefix plus canonical events for the requested key. It validates stream heads, each event's transaction/receipt association and the cutover boundary.
4. Preserve the current strict per-key `effective_from_tick` increase and `supersedes_event_id` chain. Different subject/selector keys remain independent histories within the collection stream; do not choose a cross-key winner. The persisted collection `global_sequence` provides append order.
5. A checkpoint/tail reader must retain the canonical collection stream revision and all frozen legacy head revisions in its source vector. The existing qualification reader does not yet consume checkpoints.

The v2 qualification record should use a separately registered versioned EventSchema/event identity so v1 `source_stream_id` and `source_revision` keep their legacy meaning. The cutover marker also needs its own EventSchema. Do not reinterpret or rewrite v1 events.

The cutover payload and equal-effective-tick precedence are proposed here, not yet approved or implemented. Before writing migration code, confirm the scope encoding and revision API semantics. No persistent event or runtime was changed for this proposal.

## Static evidence

- `backend/app/gameplay/organization_qualification_runtime.py`: `qualification_stream()` is key-scoped; `record()` compares `expected_revision` with the length of that key history; `QualificationRecord.source_revision` is set to that per-key next revision; `_history()` validates the full legacy stream and per-event receipts.
- `backend/app/gameplay/organization_qualification_event_schema.py`: the existing persisted event remains `gameplay.organization.membership_qualification_recorded@1`.
- `backend/app/gameplay/event_store.py`: durable receipts and stream revisions are attached to the existing transaction/event records; no history-rewrite migration API was found in the prior audit.
- Formal read-only source `docs/architecture-v2/03-事实类型/04-FactType完整schema.md`: one collection stream per collection, `stream_id = fact_type_id`, CAS revision, and total FactType ID limit 128.
- Prior source inspection and path details are in `docs/verification/a-organization-qualification-facttype-closure-20261210.md`.

Static only. No migration, runtime, EventSchema, or test changes were made for this follow-up. The current A worktree's Organization qualification outbox test evidence remains separate and does not validate this cutover contract.

## Approved implementation contract

1. Keep `gameplay.organization.membership_qualification_recorded@1` and all existing per-key streams readable without rewriting events or receipts.
2. New canonical events use versioned event identities and append to `fact:organization:<scope_id>:membership_qualification`.
3. The first write for a given `(subject_ref, selector)` appends a cutover marker and its new qualification event in one atomic transaction. The marker pins the exact old stream head and last event ID. The canonical collection revision accounts for both events.
4. Later writes for that key append only the canonical qualification event. Their `expected_revision` is the collection stream head. `source_revision` equals the event envelope's canonical stream revision.
5. Historical reads validate the canonical stream and each referenced frozen legacy stream prefix, then evaluate only the requested key. A post-cutover legacy append, missing marker, head mismatch, corrupt receipt, revision gap or malformed event returns `unknown`.
6. Preserve strict increase of `effective_from_tick` within one key. Different keys are independent. Persisted `global_sequence` is collection order, not a cross-key winner rule.
7. Do not claim full Owner/FactType closure with this runtime slice. The Organization top-level Owner declaration, qualification Pack FactType, Resolver/model contract and production command route remain separate goal-two gaps. `event_store.py`/`models.py` are not modified.

The two scope/revision approvals affect the caller API and persisted source revisions, so all command construction sites must be updated and verified with multi-key, exact-retry, durable-reopen and checkpoint-tail tests.

## Shared EventSchema snapshot compatibility gate

The runtime migration cannot safely register its new event identities in the central schema factory until durable-store compatibility is resolved. `DurableGameplayEventStore` compares the registry stored in SQLite metadata with the supplied registry using exact snapshot equality during open. A newly registered schema therefore makes an old database fail before reads or writes are available.

Reproduction used Python `3.12.2`, `app.__file__` under the A worktree, and a fresh SQLite database on F. A v1 qualification event was committed and the store closed. Reopening with the same registry plus `gameplay.organization.membership_qualification_recorded@2` returned `GameplayEventStoreSnapshotError: gameplay_snapshot_event_schema_registry_mismatch`, exit `0` for the reproducer. Raw output is `F:/paralls-verification/thread-a/a-organization-qualification-canonical-cutover-20261211-02/registry-mismatch-reproduction.log`.

The first setup attempt stopped before creating an event because the probe omitted required causation/correlation IDs. Its output is preserved in `F:/paralls-verification/thread-a/a-organization-qualification-canonical-cutover-20261211-01/registry-mismatch-reproduction.log`; it is not counted as a successful reproduction.

### Candidate handling

1. **Recommended: additive registry compatibility in `event_store.py`.** On open, accept a stored registry only when every stored `(event_type, schema_version, schema_digest)` is present and identical in the supplied registry. Continue rejecting removals and digest/version changes. Use the existing first-write metadata update to persist the expanded registry. Add tests for old-database reopen/read, new-version append, subsequent reopen, and rejection of changed historical digests.
2. **Defer the runtime cutover until an operational database migration is defined.** This avoids changing the shared file, but requires a separately owned, auditable migration for every persisted database before the new code can start. No such migration mechanism or database inventory is present in A.

The first option is a shared storage-core change explicitly listed as a common boundary in `BOUNDARIES.md`. No `event_store.py` or `models.py` change has been made. Project-lead ruling is required before implementing this compatibility layer.
