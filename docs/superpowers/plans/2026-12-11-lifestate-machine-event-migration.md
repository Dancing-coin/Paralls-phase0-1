# LifeState Machine Event Migration Implementation Plan

> Execution follows the unified Architecture v2 Goal in the existing mixed A worktree. No commit, push, or merge is authorized by this unit.

**Goal:** Move new canonical LifeState transitions to registered Machine `transitioned@2` while preserving historical `life_state_changed@1/@2` reads, event privacy, source pins, idempotency, and replay behavior.

**Architecture:** Keep `CanonicalLifeStateAuthority` as the sole LifeState writer and use the shared Machine evaluator for the generic event contract. New events stay on the existing LifeState stream. The domain reader folds legacy events before the first Machine v2 event and fails closed on legacy writes after that cutover point. Existing production consumers are extended to read both forms.

**Tech Stack:** Python 3.12.2, pytest, existing EventSchema registry and `ProjectionCheckpoint` APIs.

**Spec:** Formal migration specification `docs/superpowers/specs/2026-11-22-architecture-v2-migration-spec.md`, formal plan M1-6 entry, `docs/architecture-v2/02-原语/04-事件schema规格.md` §4.2, and accepted direction in `docs/verification/architecture-v2-target2-decision-matrix-20261211.md`.

## Global Constraints

- Preserve `gameplay.character.life_state_changed@1/@2` schemas and historical payloads.
- Use `gameplay.machine.transitioned@2` for new successful LifeState transitions.
- Keep the canonical stream, authority principals, source pins, command/idempotency identity and `project` event visibility.
- Keep the LifeState FactType's private read contract and do not change EventStore or model-core files.
- Do not claim clean-checkout, integration, full backend, Harness all or M8 verification from mixed-worktree tests.

## Review Focus

- Legacy durable receipts must exact-replay after writer cutover.
- Legacy and Machine events fold in global order; a legacy event after the first Machine v2 event fails closed.
- Source revisions remain transaction-pinned and stale/forged inputs produce zero writes.
- Morale, Population, Soul, Equipment, combat and world replay consumers preserve their current LifeState decisions.
- P-3 projection and the LifeState Pack alias recognize the new event without altering old EventSchema digests or broadening external visibility.

---

### Task 1: Canonical Machine v2 writes and LifeState history reader

**Files:**
- Modify `backend/app/gameplay/life_state_runtime.py`
- Test `backend/tests/test_life_state_case_death_caller.py`
- Test `backend/tests/test_population_activation_presence_service.py`

**Interfaces:**
- Consume `evaluate_machine_transition()` with the registered `machine_def/life_state@1` state graph.
- Produce `gameplay.machine.transitioned@2` on `gameplay:character:life:{actor_ref}` for accepted initial-alive and case-death writes.
- Preserve `visibility_policy="project"`. Use the existing policy reference as `condition_ref`, its `@N` suffix as `condition_revision`, and source event IDs as `evidence_refs`. Pin actual source stream revisions in the existing `AtomicEventBatch`.
- Read both legacy events and Machine transitioned v2. The first Machine v2 event is the cutover fence.

- [x] Add `test_case_death_emits_machine_transition_v2_fact` and `test_initial_alive_emits_machine_transition_v2_fact`, asserting schema, FactType, policy reference/revision and evidence refs.
- [x] Add `test_case_death_reads_legacy_prefix_before_machine_v2_tail`, `test_case_death_rejects_legacy_event_after_machine_cutover_without_writes`, and `test_legacy_life_state_receipt_replays_exactly_after_writer_cutover`.
- [x] Run the LifeState tests and confirm the new event assertions fail against the current writer.
- [x] Implement the event mapping and one ordered dual-read helper in the existing LifeState authority.
- [x] Run both focused LifeState modules and check stale-source and idempotency paths. Current mixed-worktree focused verification is recorded in `docs/verification/a-lifestate-machine-reader-migration-20261211.md`.

### Task 2: Production consumer and Pack schema closure

**Files:**
- Modify `backend/app/gameplay/event_schema_registry.py` and `packs/life_state/fact_types/life_state.yaml`
- Modify LifeState readers in `backend/app/gameplay/morale_refold_runtime.py`, `backend/app/gameplay/soul_life_sources.py`, `backend/app/gameplay/canonical_combat_authority.py`, `backend/app/gameplay/combat_durable_adapter.py`, `backend/app/services/equipment_command_service.py`, `backend/app/population_continuity/activation_presence.py`, `backend/app/world_runtime/replay_participants.py`, `backend/app/world_runtime/replay_checkpoint.py`, and `backend/app/gameplay/m6_5_siege_runtime.py`
- Update corresponding tests and `docs/verification/selection/life_state.json`

- [x] Add or adapt tests so every exact-match production reader handles legacy and new events equivalently; M6-5 uses the Machine payload's declared FactType and was statically confirmed.
- [x] Preserve `life_state@v1` and add a v2 alias for historical LifeState events plus Machine `transitioned@2`.
- [x] Update consumers and P-3 FactType mapping without widening external read authorization.
- [x] Run LifeState, Morale, Presence, Equipment, combat, world replay and EventSchema subsets. Current combined result is recorded in the linked evidence; no individual-commit or integration scope is implied.

### Task 3: Evidence and A ledger

**Files:**
- Add/update `docs/verification/` evidence and `docs/verification/selection/life_state.json`
- Update A `board.md`, `handoff.md`, and current `daily` entry

- [x] Before each final pytest run, set A-worktree `PYTHONPATH` and verify `app.__file__`; use Python 3.12.2 and F-rooted temporary/output directories.
- [x] Run LifeState and frozen shared-replay selections against the current A worktree.
- [x] Run `git diff --check` and docs Harness after evidence/ledger edits. Final docs Harness evidence is recorded in the migration evidence and H-A-833.
- [x] Report mixed-worktree verification and list clean checkout, full backend, Harness all, integration, deployment and M8 as unverified. M1-6 remains in progress because authoritative event-time semantics and revision-triggered reevaluation are unresolved.

