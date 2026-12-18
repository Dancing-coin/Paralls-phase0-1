# LifeState production source and event-time audit

Date: 2026-12-12  
Scope: static inspection of the current A mixed worktree at HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`. No runtime behavior or refs changed.

## Findings

- `gameplay.conflict.terminal_outcome_recorded` is registered in `backend/app/gameplay/event_schema_registry.py`, consumed by validation/read paths in `action_consequence_runtime.py`, `life_state_runtime.py`, `soul_life_sources.py`, and `world_runtime/replay_participants.py`, and declared as an action-graph event. The repository search found no production application writer. Matches outside those declarations/readers are test fixtures.
- `CaseDeathLifeStateCaller.record_confirmed_case_death()` is defined in `life_state_runtime.py`; repository search found no call from `backend/app`. All direct call sites found are tests. The confirmed-death adapter therefore does not currently form a production write path.
- `CanonicalLifeStateAuthority` is instantiated by the production Population/Presence activation service for initial-alive admission. The two verified source events are activation and presence. Their current call into the LifeState writer does not pass an authoritative tick.
- `GameplayEvent.event_time` is optional envelope metadata in `models.py`. The generic Machine commit helper requires `authoritative_tick` and writes it to `event_time`; the LifeState authority's `build_atomic_event_batch` calls for Machine v2 do not set `event_time`.
- The formal Machine EventSchema payload lists FactType, state endpoints, condition reference/revision and evidence references, without an event-time payload field. Event-time semantics belong to the event envelope if adopted.

## Static commands and boundaries

From the A repository root:

```powershell
rg -n "gameplay\.conflict\.terminal_outcome_recorded|terminal_outcome_recorded" backend/app backend/tests packs
rg -n "CaseDeathLifeStateCaller|record_confirmed_case_death" backend/app backend/tests
rg -n "event_time" backend/app/gameplay/life_state_runtime.py backend/app/population_continuity/activation_presence.py backend/app/gameplay/action_consequence_runtime.py backend/app/gameplay/event_schema_registry.py backend/app/gameplay/models.py
```

These searches establish repository-level literal/call-site evidence only. They do not exclude dynamically loaded or external producers. No pytest or Harness command was run for this static audit.

## Required input and recommendation

The event-time decision alone cannot close confirmed-death production. A production authority/producer must first be identified for the terminal fact, including its Owner, event contract, stream, source revision and authoritative tick. The A thread should not invent a Combat Owner or a second terminal event source from these static matches. Keep `CaseDeathLifeStateCaller` as an unconnected adapter until the project lead supplies or approves the authority path. Once identified, pass its explicit authoritative write tick to LifeState and persist it only as `GameplayEvent.event_time`, with exact-retry identity covering the tick.

The project lead has been asked separately to choose between explicit caller-supplied authoritative tick and sequence-only LifeState history. That choice remains pending. If sequence-only is chosen, tick-based historical LifeState reads must remain unavailable/unknown for events without time.

## Classification

- **Static inspection:** terminal-event production literal/call-site search, LifeState caller search, and event-time field/call search.
- **Previously verified in mixed A worktree:** LifeState Machine v2/legacy read compatibility and selected downstream consumers, as documented in `a-lifestate-machine-reader-migration-20261211.md`.

## Event-time ruling options

The project lead has not yet supplied a ruling. The choices are:

1. **Envelope metadata only (recommended).** Keep the current Machine EventSchema payload unchanged. When the source authority has a trusted tick in the same transaction, the LifeState adapter receives that tick and writes it only to `GameplayEvent.event_time`. Exact idempotency identity includes the tick. Events predating a trusted tick remain sequence-readable, but a query that depends on `as_of_tick` returns `unknown` when their temporal position cannot be established. This respects the existing event payload contract and does not invent a clock.
2. **Sequence-only LifeState.** Keep LifeState ordered only by committed stream/global sequence and do not add `event_time`. Tick-bounded LifeState reads remain unavailable or `unknown` for those events. This avoids new time semantics, but leaves the generic Machine writer's authoritative-tick requirement unresolved for LifeState and cannot provide tick-based historical qualification from these events.
3. **Versioned payload time.** Add an explicit time field in a newly versioned Machine/LifeState event contract. This changes persisted payload semantics and conflicts with the current Machine schema's timestamp exclusion, so it would require a formal spec/schema amendment and a separate reader/cutover plan.

The recommended first option requires the Population/Presence producer to pass its authoritative tick. It does not solve the separate terminal-death source gap. Before connecting a terminal transition, the responsible domain must identify its Owner, production event type/schema, stream and source revision, and trusted tick source. Revision-change-triggered reevaluation remains a separate M1-6 runtime gap under every option.

No option was implemented in this audit. Status remains **pending project-lead ruling** for time semantics and **pending authoritative domain input** for terminal death.
- **Unverified:** a real production terminal-outcome writer, production confirmed-death call chain, production tick authority for both transition types, clean checkout, integration and M8.
