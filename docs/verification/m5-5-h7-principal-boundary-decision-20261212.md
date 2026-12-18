# M5-5 H7 fact-event principal boundary decision

Date: 2026-12-12  
Scope: current A mixed worktree, static source/formal-rule audit  
Classification: verified static; implementation not changed

## Requirement and current evidence

The formal source is `D:/Users/User/Documents/Unreal Projects/Paralls-docs/docs/architecture-v2/00-总纲/03-反模式与硬约束.md:128-130`: only an L3 principal may submit a fact event, enforced by EventSchema rejection. The layered-boundary text also states that only L3 Owners have fact write authority. The existing implementation does not establish that invariant at every persisted append path.

- `backend/app/gameplay/event_store.py:230-250` exposes `append_batch(payload, authority_contexts=None)`. It validates batch shape, idempotency, stream revisions and any configured authority-stream rules, then commits. `authority_contexts` is optional and is used for existing authority-stream validation at lines 296-314. It does not attest an L3 principal for each FactType event.
- `backend/app/gameplay/models.py` stores `IdempotencyRecord.principal_ref` inside the submitted batch. By itself this is caller-asserted metadata, not authenticated caller identity.
- `backend/app/gameplay/event_schema_registry.py:16-21` registers event type, schema version and schema digest. It does not bind the event to a FactType Owner or an authenticated L3 submission capability.
- `backend/app/gameplay/fact_type_registry.py` compiles Owner-to-FactType declarations. That registry is not currently an append authorization policy.
- `OwnerCommitBuilder` in `backend/app/gameplay/owner_runtime_base.py:10-42` builds batch metadata and events, but callers can also submit batches directly. Existing runtimes use both patterns.
- `main.py` production store construction and optional EventSchema registry enforcement are documented in `docs/verification/architecture-v2-goal2-gap-matrix-20261210.md` and the current Owner/schema closure audits. That evidence does not prove all test, migration, administrative or non-gameplay stores use the same admission policy.
- AST inventory of `backend/app/**/*.py` found 267 syntactic direct `.append_batch(...)` sites in 92 files, with zero Python parse errors. Raw output: `F:/paralls-verification/thread-a/m55-h7-append-ast-20261212-01/ast-append-inventory.log`. This is a candidate inventory only: attribute-name matching cannot establish which receiver is an EventStore, whether the event is a FactType fact, or whether an alias/dynamic call bypasses the pattern. The AST also found unrelated `.append(...)` methods, which are not EventStore calls.

The AST candidate list requires receiver and event-family classification before it can become a producer closure. It covers only `backend/app`, not tests, scripts, dynamically resolved methods or external callers. No change was made to `event_store.py`, schemas, runtimes, tests or refs in this audit.

## Decision options

| Option | Enforcement boundary | Result and cost |
|---|---|---|
| A. Store-level mandatory L3 capability | Require an unforgeable, store-issued or injected L3 submission capability for every registered FactType event at the common append boundary. Bind the capability to canonical FactType Owner and allowed event schemas. Inventory and migrate all legitimate producers before making enforcement mandatory; retain existing event payloads and replay reads. | Strongest universal guarantee because direct append cannot bypass the gate. Requires a change to shared `event_store.py`, a complete Owner/FactType/EventSchema-to-capability mapping, and a migration plan for existing direct writers and non-v2 event families.
| B. Explicit L3 commit gateway | Route every fact-producing domain writer through a gateway that owns authorization, schema validation and append. Make raw append inaccessible to production FactType writes after migration. | Clear domain boundary, but a wrapper alone is bypassable while callers can still invoke `append_batch`. Full producer inventory and store-level restriction are still needed for H7.
| C. Check submitted principal string | Compare `IdempotencyRecord.principal_ref` with an Owner or L3 allowlist in EventSchema/FactType registration. | Smallest change, but the batch supplies that string itself. It does not prove the caller holds the declared L3 authority and therefore does not satisfy H7's authorization invariant on its own.

## Recommendation

Adopt A, implemented in stages. First complete an AST/call-site inventory classifying every persisted event append as a registered FactType write, a control/migration event, or a legacy/non-v2 write. Define a trusted L3 capability source and canonical Owner/EventSchema bindings. Add strict append-boundary authorization with zero-write rejection tests for forged, missing, wrong-Owner and unregistered capabilities. Then migrate all legitimate producers and activate the mandatory policy for the production store. Historical event reads and transaction receipts remain unchanged.

Do not start with option C as a substitute for authorization. A caller-controlled principal label can be forged.

## Required project-lead ruling

H7 cannot be completed under the earlier shared-file boundary without deciding whether A may change `backend/app/gameplay/event_store.py` and whether the owner will accept a staged repository-wide producer migration. Please choose:

1. Authorize the store-level mandatory capability and staged producer migration described in A.
2. Keep `event_store.py` immutable and accept that H7 remains unclosed until a different non-bypassable append architecture is approved.
3. Approve only principal-string matching, with the explicit consequence that it is metadata consistency and not authenticated L3 authorization.

## Status

- Static: append API, optional authority contexts, caller-provided principal metadata, schema registry contents and FactType Owner mapping separation confirmed by source inspection.
- Runtime/tests: no changes or tests in this audit.
- H7 and M5-5: incomplete pending a boundary and authority-source ruling plus complete producer inventory.
- No commit, push, merge, external-document modification or ref movement.
