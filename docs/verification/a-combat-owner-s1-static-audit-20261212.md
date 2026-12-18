# S-1 Combat Owner static audit — 2026-12-12

## Scope and provenance

This is a static audit of the Architecture v2 S-1 question, based on A's mixed worktree at source HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`. The branch is `thread-a/ownership-bond-followup-20261121`, upstream is `origin/thread-a/ownership-bond-followup-20261121`, and the branch is reported eight commits behind its upstream. No fetch, ref movement, source edit, commit, push, merge, or integration/main change was made for this audit.

The registry probe used Python `3.12.2`, `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`, and imported `app` from that A worktree. Its raw output is `F:\paralls-verification\thread-a\combat-owner-audit-20261212-01\registry-probe.log`.

## Formal question

The migration spec identifies S-1 as unresolved. Combat appears in a `denies` example but is absent from the 22 listed Owners, and it directs M0-1 to inspect actual runtimes before classification (`2026-11-22-architecture-v2-migration-spec.md`, lines 38 and 109). This audit supplies code evidence for that classification. It does not create or classify an Owner.

## Persisted writers and consumers

| Fact family | Writer and persisted identity | Consumers/replay evidence | Classification evidence |
|---|---|---|---|
| Faction relations | `CombatFactionRelationAuthority` writes `gameplay.combat.faction_relation_recorded` under `authority:combat:faction-relation` to `faction:<world>:<timeline>`; constants and writer are in `backend/app/gameplay/canonical_combat_authority.py:23-24,53-105`. Production construction is in `backend/app/main.py:3608-3609`, authorized for `world_admin`. | `combat_durable_adapter.py:466` checks the committed faction event. `replay_participants.py:1138-1145,1229-1279` includes the event/principal and captured sources in the common combat replay participant. | Dedicated durable principal and policy revision `combat-faction@1`; no registered v2 Owner declaration was found by this audit. |
| Threat relations and encounters | `CanonicalCombatThreatAuthority` uses `authority:combat:threat-relation` / `gameplay.combat.threat_relation_recorded` and `authority:combat:encounter` / `gameplay.combat.encounter_begun` and `gameplay.combat.encounter_ended`; constants are at `canonical_combat_authority.py:25-29`, class begins at line 476. `main.py:2143` constructs the threat authority. | The adapter composes the threat authority (`combat_durable_adapter.py:79`). The replay participant explicitly maps these event types (`replay_participants.py:1138-1145`). | Dedicated combat policy and encounter lifecycle behavior exist in code, but formal Owner classification and registered FactTypes are not established here. |
| Authenticated physics contact | `PhysicsContactReceiptAuthority` persists `gameplay.combat.physics_contact_receipt_recorded` under `authority:combat:physics-contact-receipt`; constants at `physics_contact_receipt.py:22-23`, class at line 119. | `DurableEmbodiedCombatAdapter` admits a contact receipt and uses it with canonical source revisions (`combat_durable_adapter.py:66-111,152-204`). Replay maps the event (`replay_participants.py:1138-1145`). | This is authenticated input evidence. The code does not establish that physical contact is itself a world-combat outcome. |
| Embodied combat settlement | `DurableEmbodiedCombatAdapter` persists `gameplay.combat.embodied_settlement_recorded` under `authority:embodied:street-combat-settlement`; constants at `combat_durable_adapter.py:23-24`, writer at lines 266-290. | Canonical combat history validation reads the settlement (`canonical_combat_authority.py:872-895`); common replay captures it (`replay_participants.py:1138-1145,1229-1279`). | The persisted principal is explicitly `embodied`, so this record alone does not prove it belongs to a Combat Owner. The mapping must preserve the embodied authority boundary. |
| P5 investigation/conflict | `backend/app/gameplay/p5/investigation_conflict.py:24,29-34` writes `gameplay.conflict.*` under `authority:p5:investigation-conflict`; `stormnight_action_graph.py:78,82` declares the P5 adapter and `gameplay.conflict.` namespace. | P5 realtime/session and scripted case readers enumerate these event names. LifeState and Soul consume selected P5 death/terminal receipts as source evidence (`life_state_runtime.py:19-23,181`; `soul_life_sources.py:158-170`). | This is investigation/action workflow evidence, distinct from the canonical `gameplay.combat.*` writer families. Do not classify all `gameplay.conflict.*` events as Combat based on name alone. |

Consequences written by LifeState, Presence, Production, or Body keep their own source authority. The combat adapter pins canonical Presence, LifeState, faction, physics, and embodied revisions, but this audit does not transfer those facts to Combat.

## EventSchema and graph visibility

`create_stormnight_event_schema_registry()` is defined at `backend/app/gameplay/event_schema_registry.py:534`. Its registration calls include the current Pool, Holdings, Place, Facility, Machine, Information, Organization qualification, Ownership, ReferenceData, and platform schemas (`event_schema_registry.py:535-566`). The fixed `gameplay.conflict.*` list is registered at lines 573-582. No `gameplay.combat.*` event is registered by that factory.

The A-worktree runtime probe called `create_stormnight_event_schema_registry()` and observed:

- `gameplay.combat.faction_relation_recorded`, `gameplay.combat.threat_relation_recorded`, `gameplay.combat.encounter_begun`, `gameplay.combat.encounter_ended`, `gameplay.combat.physics_contact_receipt_recorded`, and `gameplay.combat.embodied_settlement_recorded`: each raised `EventSchemaRegistryError(event_schema_unregistered)` at schema version 1.
- `gameplay.conflict.encounter_started`, `gameplay.conflict.action_window_resolved`, and `gameplay.conflict.terminal_outcome_recorded`: each was registered at v1 with the expected Stormnight digest.

This is direct factory evidence for schema registration, not a complete P-3 graph projection test. The P5 graph namespace is explicitly limited to `gameplay.conflict.` (`stormnight_action_graph.py:82`); no matching Combat schema/FactType registration was found by the static searches. Combat graph visibility remains a specific gap to verify after the Owner and FactType classification.

## Candidate classification for project-lead ruling

1. **Recommended — register Combat as a native Owner.** Its dedicated faction, threat, and encounter authorities persist policy-governed combat facts, and the runtime already composes them as a distinct source family. Map only Combat-owned relation/encounter facts to Combat FactTypes. Keep physics contact as authenticated input evidence, keep embodied settlement under its explicitly embodied principal until its Owner is settled, and keep downstream LifeState/Presence/Production facts with their existing Owners. This option requires resolving the 22-Owner list discrepancy, declaring FactTypes/EventSchemas, and adding production registry/graph visibility.
2. **Alternative — no Combat Owner.** Treat the combat authorities as orchestration and assign every persisted fact to existing Owners. This requires naming an authoritative existing Owner for faction relations, threat relations, and encounter lifecycle, with source-specific write contracts. The current code and formal Owner table do not establish that mapping.

The code evidence favors option 1 for the three canonical relation/encounter facts. It does not justify absorbing the embodied settlement, authenticated physics receipt, P5 investigation workflow, or downstream consequences into that Owner. No Owner declaration, FactType, schema, or runtime was changed pending the ruling.

## Verification classification

- **Static cross-reference:** writer constants/classes, production constructors, source readers, replay participant mapping, P5 distinction, and schema factory registration list. Evidence is limited to the listed repository paths and `rg` matches.
- **Runtime probe:** A-worktree import identity and exact v1 lookups in the production EventSchema factory, recorded in the raw log linked above. This is not pytest, a full test suite, or P-3 projection verification.
- **Not run:** Combat pytest, EventSchema graph projection test, full backend, Harness `all`, clean checkout, integration, deployment, or M8.

The docs Harness profile was run after this audit was added to the ledger and gap matrix. It passed all six checks, `overall_docs_passed=True`, with `overall_harness_passed=True`, cleanup passed, exit `0`. Exported evidence is `F:\paralls-verification\thread-a\combat-owner-audit-docs-20261212-01\`; raw CLI log is `F:\paralls-verification\thread-a\tmp-combat-owner-audit-docs-20261212-01\harness.log`. Harness revision was A HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5` plus dirty worktree digest `4f1b2fc2041d57a7dc0559d65eb807a315b99940e1001c41fccea8e88dd68dc3`.

## Commands and raw result

The probe ran with `F:\codex-temp\thread-a-python312\Scripts\python.exe`, Python `3.12.2`, and A-worktree `PYTHONPATH`. Exact raw lines are preserved in `F:\paralls-verification\thread-a\combat-owner-audit-20261212-01\registry-probe.log`. All six `gameplay.combat.*` lookups returned `NOT_REGISTERED EventSchemaRegistryError: event_schema_unregistered`; all three sampled P5 `gameplay.conflict.*` lookups returned `REGISTERED v1` with their Stormnight digests. `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
