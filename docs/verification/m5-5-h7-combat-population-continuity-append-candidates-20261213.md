# M5-5 H7 Combat and Population Continuity append candidates

Date: 2026-12-13  
Scope: reconcile 11 persisted event names exposed by the current direct append inventory against the H7 owner-input CSV.  
Classification: static writer/caller/replay audit with focused tests. No runtime, schema, Pack, Owner declaration, or shared EventStore code changed.

## Findings

The direct append inventory contains seven append sites across Canonical Combat, the durable embodied-combat adapter, and physics-contact receipt authority. They emit six event names because encounter admission has two writer paths. `gameplay.combat.embodied_settlement_recorded` was already present in H7. The four additional Canonical Combat names are `gameplay.combat.faction_relation_recorded`, `gameplay.combat.encounter_begun`, `gameplay.combat.encounter_ended`, and `gameplay.combat.threat_relation_recorded`. The separate `gameplay.combat.physics_contact_receipt_recorded` append is authenticated physical-input evidence, not a combat outcome.

The current CSV also omitted six Population Continuity event names resolved from direct and dynamic append construction:

| Event | Writer and caller evidence | Reader/replay evidence |
| --- | --- | --- |
| `gameplay.combat.faction_relation_recorded` | `CombatFactionRelationAuthority.record` appends at `canonical_combat_authority.py:87`. The authenticated world-admin route composes it in `main.py:3611`. | Combat source validation and the combat replay participant bind the faction principal. |
| `gameplay.combat.encounter_begun` | `begin_admitted_encounter` and `begin_encounter` append at `canonical_combat_authority.py:573` and `:777`. The production WebSocket admission calls `begin_admitted_encounter` in `main.py:5247`. No app caller was found for `begin_encounter`. | Encounter projection and replay participant consume the lifecycle event. |
| `gameplay.combat.encounter_ended` | `end_encounter` appends at `canonical_combat_authority.py:805`. No app caller was found. | Encounter projection and replay participant consume the lifecycle event. |
| `gameplay.combat.threat_relation_recorded` | `record_confirmed_hit` appends at `canonical_combat_authority.py:997`. The production street-combat path reaches it through `combat_durable_adapter.py:122` and `main.py:5329`. | Combat history validation, projection and replay participant consume the event. |
| `gameplay.combat.physics_contact_receipt_recorded` | `PhysicsContactReceiptAuthority.record` appends at `physics_contact_receipt.py:158`. The production street-combat WebSocket path verifies and records the receipt in `main.py:5299-5304`. | Receipt lookup and the physical-input replay participant validate/read it. |
| `population.activation.region_assigned` | `ProfileActivationAuthority.assign_profile_region` appends on the population stream at `activation.py:730`. The current `main.py` search found no production caller. | Activation projection/replay, publication cadence admission and Survival source validation consume the event. |
| `population.world.pause` | `WorldContinuityRuntime.pause` reaches `_transition`, which builds `population.world.{action}` and appends in `world.py:511,1012`. The searched app tree showed no production caller. | `is_paused` reads the latest pause record. |
| `population.world.resume` | `WorldContinuityRuntime.resume` uses the same `_transition` append in `world.py:518,1012`. Startup cadence publication calls `resume` when the world stream is empty. | Cadence publication and confirmation-context validation consume the resume event. |
| `population.world.member_ledger_recorded@1` | `WorldContinuityRuntime._append_member_record` selects and appends the event in `world.py:206-224` for ledger registration and member-result operations. No production app caller was found. | Member-ledger full replay and checkpoint-plus-tail replay validate the record and its source receipts. |
| `population.world.member_handoff_recorded@1` | The shared append method selects this event for `prepare_member_handoff` in `world.py:217,383`. No production app caller was found. | Member-ledger replay validates handoff records and their source references. |
| `population.world.member_reentry_recorded@1` | The shared append method selects this event for `register_member_reentry` in `world.py:217,248`. No production app caller was found. | Member-ledger replay validates reentry records and their source references. |

All 11 names are now represented as `unmapped` with zero exact governed contracts and blank canonical Owner/FactType/producer-capability mappings. The current source search found no exact Pack FactType mapping or Stormnight factory registration. The three member-ledger names do have v1 schema registrations in the local member-ledger schema helper, but that helper is only invoked by a test fixture and is not included in the production Stormnight factory. The Population pause/resume writer derives names dynamically, so their writer classification relies on the action-specific call chain, not a read-side string alone.

The Combat S-1 Owner classification remains unresolved. The physics-contact row is explicitly tracked as authenticated input evidence. Replay principal bindings, runtime principal strings, and local schema declarations do not establish a canonical Owner or authenticated L3 append capability.

## H7 CSV reconciliation

Added five rows under `combat`, one under `activation`, two under `world_continuity`, and three under `member_ledger` to the external H7 owner-input CSV. It now contains 184 unique event rows and 26 columns, with 3 `canonical-evidence`, 111 `contract-only`, and 70 `unmapped`. The 11 additions each have zero exact governed contracts, no exact Pack FactType mapping, and no exact Stormnight factory registration. Canonical mapping fields remain blank.

The 11 additions were cross-checked against the six current governed-contract catalog partitions. No exact contract reference matched any of these event names. The full 184-row CSV reconciliation found 184 unique event names across 26 columns with status counts 3/111/70, no exact contract hits for the 11 additions, no production-factory schema registration for them, and no populated canonical Owner/FactType/capability fields.

## Verification

- Combat writer/replay selection: 8 modules, `123 passed, 6 warnings` in 47.96 seconds. Log: `F:/paralls-verification/thread-a/h7-combat-family-tests-20261213-02/pytest.log`.
- Population Continuity writer/replay selection: 5 modules, `84 passed, 2 warnings` in 6.72 seconds. Log: `F:/paralls-verification/thread-a/h7-population-continuity-family-tests-20261213-01/pytest.log`.
- The direct-syntax inventory contains seven Combat/physics append rows, with five new event names beyond the already listed embodied settlement event, plus the six Population Continuity names above.
- Harness `docs` passed all six checks and cleanup, exit `0`, run ID `ce1e4fe269224e29b4d0b8b330d445de`. `git diff --check` passed and `.harness` had no changes.
- After recording H-A-1040, Harness `docs` passed all six checks and cleanup, exit `0`, run ID `b31eac34e70f47c884a36da4427677e2`.

This closes only these eleven candidate rows. The remaining append-site writer-family closure, canonical mappings, trusted common-boundary capability decision, full backend, Harness `all`, integration, deployment, and M8 remain open. `event_store.py` was not modified.

## Dynamic append-payload resolution follow-up — 2026-12-13

The five `CanonicalCombatThreatAuthority` and `CombatFactionRelationAuthority` dynamic `event_specs` rows in the external `append-payload-classification.csv` now resolve to four existing candidate event names:

| Writer method | Event |
| --- | --- |
| `CombatFactionRelationAuthority.record` | `gameplay.combat.faction_relation_recorded` |
| `CanonicalCombatThreatAuthority.begin_admitted_encounter` | `gameplay.combat.encounter_begun` |
| `CanonicalCombatThreatAuthority.begin_encounter` | `gameplay.combat.encounter_begun` |
| `CanonicalCombatThreatAuthority.end_encounter` | `gameplay.combat.encounter_ended` |
| `CanonicalCombatThreatAuthority.record_confirmed_hit` | `gameplay.combat.threat_relation_recorded` |

The five payload-classification rows map to four events already present in the owner-input CSV, so the CSV row count and statuses do not change. This update records the constant-to-callsite resolution only. Canonical Owner/FactType mappings and shared append-boundary capability remain open.

Current-tip revalidation ran `test_canonical_combat_authority.py`, `test_canonical_combat_lifecycle.py`, `test_combat_replay_participant.py`, `test_combat_faction_admin_application.py`, `test_combat_faction_spawn_production.py`, `test_combat_durable_adapter.py`, `test_combat_settlement_threat_consumer.py`, `test_street_combat_transport.py` and `test_street_combat_durable_owner.py`; result was `95 passed, 5 warnings`. Raw output: `F:/paralls-verification/thread-a/h7-combat-dynamic-classification-tests-20261213-01/pytest.log`.
