# LifeState Machine event-time contract decision

Date: 2026-12-12  
Branch: `thread-a/ownership-bond-followup-20261121`  
HEAD: `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`  
Classification: static source and formal-text audit only

## Evidence

- The formal EventSchema specification at `D:/Users/User/Documents/Unreal Projects/Paralls-docs/docs/architecture-v2/02-原语/04-事件schema规格.md:424-427` says event identity excludes timestamps and states that timestamps are prohibited in events. The text does not distinguish FactType payload from event-envelope metadata.
- `backend/app/gameplay/models.py:80-92` defines `GameplayEvent.event_time` as optional, nonnegative integer metadata. `build_atomic_event_batch()` in `backend/app/gameplay/settlement_plan.py:291-365` currently creates events without an `event_time` parameter.
- `commit_machine_transition()` in `backend/app/gameplay/machine_runtime.py:137-254` requires a nonnegative `authoritative_tick`, includes it in both canonical and input digests, derives the idempotency key from the input digest, and stores it as `GameplayEvent.event_time`. Exact retry therefore requires the same tick.
- `CanonicalLifeStateAuthority.initialize_alive_from_presence()` and `settle_case_death()` call `evaluate_machine_transition()` to form the Machine v2 payload, then submit through `build_atomic_event_batch()`. Neither accepts or supplies `authoritative_tick`; both currently leave the optional event-envelope `event_time` unset. Their command idempotency key is supplied by the caller.
- `M6_5_SiegeRuntime._event_time_for_input()` in `backend/app/gameplay/m6_5_siege_runtime.py:465-468` is an existing pattern that prefers the source event's time and otherwise asks an authoritative world-tick provider. It returns `None` if neither exists.

## Decision options

| Option | Contract | Cost and verification consequence |
|---|---|---|
| A. Authoritative envelope time | Keep Machine v2 payload unchanged. Freeze the authoritative tick at command admission, persist it as `GameplayEvent.event_time`, include it in the LifeState command receipt identity, and require exact retries to reuse it. If no authoritative tick is available, reject before append. Clarify that the formal no-timestamp rule applies to FactType payload and that trusted envelope time is allowed. | Aligns LifeState with the existing Machine commit API and event model. Requires a small formal-text clarification and tick propagation from an authoritative source. Tests must cover source time, clock fallback, absent-clock zero-write rejection, and exact/changed-tick retry behavior.
| B. Sequence-only LifeState Machine events | Keep both payload and envelope free of timestamps. Amend the generic Machine contract to permit event-time-independent transitions without `authoritative_tick`, using stream/global ordering only. | Aligns with a literal prohibition on timestamps anywhere in an event. Changes the current generic Machine writer, its digest contract, and all callers that assume a required tick. It provides no temporal point for LifeState transitions.

## Recommendation

Adopt Option A, with an explicit distinction between immutable domain payload and trusted envelope metadata. The LifeState producer must freeze the tick once and carry it through retries. Prefer a committed source event's `event_time`; otherwise obtain the command's authoritative world tick at admission. If neither exists, reject without writing. A retry with a different frozen tick must be rejected under the existing caller idempotency key. Do not infer a tick from wall time, stream revision, or global sequence.

This recommendation needs the project lead's ruling because the formal wording currently does not make the payload/envelope distinction.

## Status

- Static evidence: verified by current A-worktree source inspection and read-only formal-document inspection.
- Runtime behavior: not changed or tested for this audit.
- M1-6: remains in progress. Revision-triggered Machine reevaluation is a separate unimplemented mechanism and is not resolved by the time-contract decision.
- No source code, tests, Pack data, external formal documents, commits, pushes, merges, or refs were changed by this audit.
